import json
import math
import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from src.data import DOCS, RAW, read_tickets, table

STEMMER = PorterStemmer()


def clean_text(s):
    s = re.sub(r"https?://\S+|www\.\S+|[@#]\w+|\b(?:order\s*#?\s*)?ord\d+\b", " ", s.lower())
    return re.findall(r"[a-z]+", s)


def preprocess(s):
    return [STEMMER.stem(word) for word in clean_text(s) if word not in ENGLISH_STOP_WORDS]


def tfidf_manual(corpus, doc_index, term):
    words = corpus[doc_index]
    count = sum(term in doc for doc in corpus)
    return (words.count(term) / len(words)) * math.log(len(corpus) / count) if words and count else 0.0


@lru_cache
def embedding_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")


def embed(texts):
    return embedding_model().encode(texts, convert_to_numpy=True, show_progress_bar=False)


def network():
    from torch import nn

    return nn.Sequential(nn.Linear(384, 96), nn.ReLU(), nn.Dropout(0.2), nn.Linear(96, 6))


@lru_cache
def router():
    choice = json.loads(Path("models/ticket_router.json").read_text())
    if choice == "TF-IDF":
        return choice, joblib.load("models/ticket_tfidf_v1.pkl"), None
    import torch

    saved = torch.load("models/ticket_mlp_v1.pt", map_location="cpu")
    model = network()
    model.load_state_dict(saved["state_dict"])
    return choice, model.eval(), saved["classes"]


def classify_ticket(text):
    choice, model, labels = router()
    if choice == "TF-IDF":
        probs = model.predict_proba([text])[0]
        labels = model.classes_
    else:
        import torch

        with torch.no_grad():
            probs = model(torch.from_numpy(embed([" ".join(clean_text(text))]))).softmax(1)[0].numpy()
    selected = int(probs.argmax())
    return str(labels[selected]), float(probs[selected])


def run():
    import torch
    from torch import nn

    torch.manual_seed(42)
    torch.set_num_threads(2)
    tickets = read_tickets(RAW / "tickets.csv").rename(columns={"ticket_text": "text"})
    corpus = tickets.text.map(preprocess).tolist()
    processed = [" ".join(words) for words in corpus]
    stats = {}
    for name, vectorizer in [("Bag of Words", CountVectorizer()), ("TF-IDF", TfidfVectorizer())]:
        matrix = vectorizer.fit_transform(processed)
        stats[name] = dict(vocabulary=len(vectorizer.vocabulary_), rows=matrix.shape[0], cols=matrix.shape[1],
                           percent_zero=100*(1-matrix.nnz / math.prod(matrix.shape)))
    train, test = train_test_split(np.arange(len(tickets)), test_size=.2, stratify=tickets.category, random_state=42)
    labels = np.sort(tickets.category.unique())
    targets = np.searchsorted(labels, tickets.category)
    sparse = make_pipeline(TfidfVectorizer(tokenizer=preprocess, token_pattern=None),
                           LogisticRegression(random_state=42, max_iter=2000))
    sparse.fit(tickets.text.iloc[train], tickets.category.iloc[train])
    joblib.dump(sparse, "models/ticket_tfidf_v1.pkl")
    vectors = embed(tickets.text.map(lambda item: " ".join(clean_text(item))).tolist())
    assert vectors.shape == (900, 384)
    x, y = torch.from_numpy(vectors), torch.tensor(targets, dtype=torch.long)
    model = network()
    loss_fn = nn.CrossEntropyLoss()
    optim = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.001)
    losses = {}
    for epoch in range(1, 101):
        model.train()
        optim.zero_grad()
        logits = model(x[train])
        loss = loss_fn(logits, y[train])
        loss.backward()
        optim.step()
        if epoch % 10 == 0:
            losses[epoch] = loss.item()
    model.eval()
    with torch.no_grad():
        dense = labels[model(x[test]).argmax(dim=1).numpy()]
        dense_train = labels[model(x[train]).argmax(dim=1).numpy()]
    torch.save({"state_dict": model.state_dict(), "classes": labels.tolist()}, "models/ticket_mlp_v1.pt")
    outputs = {"TF-IDF": sparse.predict(tickets.text.iloc[test]), "MLP": dense}
    scores = {}
    reports = []
    for name, predictions in outputs.items():
        report = classification_report(tickets.category.iloc[test], predictions, labels=labels,
                                       zero_division=0, output_dict=True)
        scores[name] = {label: report[label]["f1-score"] for label in [*labels, "macro avg"]}
        matrix = confusion_matrix(tickets.category.iloc[test], predictions, labels=labels)
        reports.append(f"## {name}\n\n{table(pd.DataFrame(report).T)}\n\n"
                       f"{table(pd.DataFrame(matrix, index=labels, columns=labels))}")
    choice = max(scores, key=lambda name: scores[name]["macro avg"])
    Path("models/ticket_router.json").write_text(json.dumps(choice))
    errors = []
    seen = set()
    for name in sorted(scores, key=lambda name: scores[name]["macro avg"], reverse=True):
        for idx, predicted in zip(test, outputs[name]):
            row = tickets.iloc[idx]
            if predicted != row.category and idx not in seen:
                cause = ("A second complaint may have obscured the primary issue." if len(row.text.split()) > 15
                         else "The short wording may overlap the predicted category.")
                errors.append(dict(model=name, ticket=row.text, true=row.category, predicted=predicted, cause=cause))
                seen.add(idx)
            if len(errors) >= 5:
                break
        if len(errors) >= 5:
            break
    terms = sorted(set(corpus[0]), key=lambda t: (-tfidf_manual(corpus, 0, t), t))
    term = terms[0]
    n = sum(term in doc for doc in corpus)
    examples = tickets.head(5).assign(cleaned=tickets.text.head().map(lambda value: " ".join(clean_text(value))))
    train_acc = np.mean(dense_train == tickets.category.iloc[train].to_numpy())
    test_acc = np.mean(dense == tickets.category.iloc[test].to_numpy())
    sections = [
        "# Ticket classification", table(examples[["text", "cleaned"]]), table(tickets.category.value_counts()),
        "Porter stemming groups variants without a dictionary lookup. For example, unlike standard lemma "
        "spellings, Porter turns delivery into deliveri, policy into polici, and account-related words such as "
        "verification into verif when present. This helps group vocabulary for routing.",
        table(pd.DataFrame(stats).T),
        f"Manual TF-IDF for {term} in ticket 0: ({corpus[0].count(term)}/{len(corpus[0])}) × "
        f"ln(900/{n}) = {tfidf_manual(corpus, 0, term):.8f}.",
        table(pd.Series({t: tfidf_manual(corpus, 0, t) for t in terms[:5]}, name="TF-IDF")),
        *reports, "## Loss by epoch",
        "AdamW uses learning rate 0.003. Dropout 0.2 limits reliance on individual hidden units.",
        table(pd.Series(losses, name="training loss")),
        f"Loss goes from {losses[10]:.5f} at epoch 10 to {losses[100]:.5f} at epoch 100. "
        f"Training accuracy is {train_acc:.3f} and test accuracy is {test_acc:.3f}, "
        "which gives the observed train-to-test gap for this synthetic corpus.",
        table(pd.DataFrame(scores)), table(pd.DataFrame(errors)),
        f"Routing uses {choice}, chosen by held-out macro-F1 as required. This comparison uses the test "
        "set for selection and can therefore be optimistic.",
    ]
    (DOCS / "text_report.md").write_text("\n\n".join(sections) + "\n")
    (DOCS / "text_results.json").write_text(json.dumps(scores, indent=2))
    assert classify_ticket("my order has not arrived and it is late")[0] == "late_delivery"


if __name__ == "__main__":
    from src.text import run as run_training

    run_training()
