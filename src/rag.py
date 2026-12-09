import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

from src.data import DOCS, PROCESSED, RAW, table
from src.llm import build_prompt, mock_llm
from src.text import clean_text, embed

STORE = PROCESSED / "policy_store.json"
SCORE_FILE = Path("models/min_policy_score.json")
QUESTIONS = [
    "My food reached after an hour, do I get anything for the wait?",
    "How long until the money is back in my bank account after cancelling?",
    "They forgot to include my raita",
    "The biryani was stone cold and soggy when it arrived",
    "Amount debited from my UPI but the order did not go through",
    "Can I pay by cash for a 3000 rupee order?",
    "I changed my mind right after placing the order, any charge?",
    "Can I use two coupons together?",
    "I got a new SIM and need to update my registered number",
    "The app freezes whenever I open the cart",
    "Do Gold members pay delivery fee on small orders?",
    "Nobody solved my issue for three days, who do I talk to?",
]
OUTSIDE = [
    "What is the capital of Australia?",
    "Recommend a good laptop under 60000 rupees",
    "How do I invest in mutual funds?",
]


def section_chunks(text):
    matches = list(re.finditer(r"^## (P\d\d)\b.*$", text, flags=re.M))
    return [{"id": match[1], "text": text[match.end():end].strip(),
             "title": match[0][7:].strip(" -"), "start": match.start(), "end": end}
            for match, end in zip(matches, [*(next_match.start() for next_match in matches[1:]), len(text)])]


def fixed_chunks(text):
    sections = section_chunks(text)
    return [{"id": f"F{start//200+1:02d}", "text": text[start:start+200],
             "policies": [row["id"] for row in sections if row["start"] < start+200 and row["end"] > start]}
            for start in range(0, len(text), 200)]


def cosine_sim(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denominator) if denominator else 0.0


def vectorize(chunks):
    vectors = embed([row["text"] for row in chunks])
    assert vectors.shape == (len(chunks), 384)
    return [dict(row, vector=vector.tolist()) for row, vector in zip(chunks, vectors)]


@lru_cache
def load_store():
    return json.loads(STORE.read_text())


def retrieve(query, k=3, store=None):
    store = load_store() if store is None else store
    vector = embed([query])[0]
    scored = [dict(row, score=cosine_sim(vector, row["vector"])) for row in store]
    return sorted(scored, key=lambda row: row["score"], reverse=True)[:k]


def keyword_search(query, store):
    tokens = set(clean_text(query)) - ENGLISH_STOP_WORDS
    return sorted(store, key=lambda row: -len(tokens.intersection(clean_text(row["text"]))))[:3]


def policy_context(query):
    chunks = retrieve(query)
    min_score = json.loads(SCORE_FILE.read_text())
    return chunks if chunks and chunks[0]["score"] >= min_score else []


def answer(query):
    return mock_llm(build_prompt(query, policy_context(query), []))


def run():
    handbook = (RAW / "policies.md").read_text()
    sections = vectorize(section_chunks(handbook))
    fixed = vectorize(fixed_chunks(handbook))
    assert len(sections) == 12
    STORE.write_text(json.dumps(sections))
    differences = [abs(cosine_sim(a["vector"], b["vector"]) -
                       cosine_similarity([a["vector"]], [b["vector"]])[0, 0])
                   for a in sections[:5] for b in fixed[:5]]
    assert max(differences) <= 1e-6
    evaluations = []
    ranks = []
    for number, query in enumerate(QUESTIONS + OUTSIDE, 1):
        expected = f"P{number:02d}" if number <= 12 else ""
        section = retrieve(query, store=sections)
        fixed_top = retrieve(query, store=fixed)
        keyword = keyword_search(query, sections)
        ranks.append((section, section[0]["score"]))
        notes = []
        section_correct = section[0]["id"] == expected
        if expected and keyword[0]["id"] != expected and section_correct:
            desired = next(row for row in sections if row["id"] == expected)
            absent = (set(clean_text(query)) - ENGLISH_STOP_WORDS) - set(clean_text(desired["text"]))
            notes.append("Vocabulary absent from matching policy: " + ", ".join(sorted(absent)))
        if expected and not section_correct:
            notes.append(f"Embedding ranked wording about {section[0]['title']} highest.")
        if expected and expected not in fixed_top[0]["policies"]:
            notes.append("The top 200-character chunk lacks the matching section text.")
        evaluations.append(dict(question=query, expected=expected, section=section[0]["id"],
                                fixed=fixed_top[0]["id"], fixed_policies=", ".join(fixed_top[0]["policies"]),
                                keyword=keyword[0]["id"], score=section[0]["score"], notes=" ".join(notes),
                                section_hits=[item["id"] == expected for item in section],
                                fixed_hits=[expected in item["policies"] for item in fixed_top],
                                keyword_hits=[item["id"] == expected for item in keyword]))
    threshold = max(score for _, score in ranks[12:]) + .000001
    SCORE_FILE.write_text(json.dumps(threshold))
    totals = {}
    for method in ["section", "fixed", "keyword"]:
        totals[method] = {f"hit@{k}": f"{count}/12 ({count/12:.1%})"
                          for k in (1, 3)
                          for count in [sum(any(row[f"{method}_hits"][:k]) for row in evaluations[:12])]}
    accepted = 0
    refused_inside = 0
    for row, (chunks, score) in zip(evaluations, ranks):
        row["answer"] = mock_llm(build_prompt(row["question"], chunks if score >= threshold else [], []))
        accepted += bool(row["expected"] and row["answer"].endswith(f"[{row['expected']}]"))
        refused_inside += bool(row["expected"] and score < threshold)
    examples = [item["text"] for item in fixed if item["text"][-1:].isalnum()][:3]
    report = [
        "# Policy retrieval", f"Section chunks: {len(sections)}. Fixed chunks: {len(fixed)}. "
        f"Largest cosine discrepancy: {max(differences):.3g} over {len(differences)} pairs.",
        "Fixed boundaries can truncate a qualification or separate it from the main rule. Examples:",
        *(f"> {sample!r}" for sample in examples),
        table(pd.DataFrame(totals).T),
        table(pd.DataFrame(evaluations).drop(columns=["section_hits", "fixed_hits", "keyword_hits"])),
        f"MIN_SCORE = {threshold:.7f}, just above the largest of the three out-of-scope scores. "
        f"All three were refused. In-scope correct citations: {accepted}/12. In-scope refusals: {refused_inside}/12. "
        "These same questions informed the threshold, so this is a development check.",
        "## Retrieval versus fine-tuning\n\n"
        "The handbook is authoritative.\n"
        "Refund timelines and delay thresholds may change.\n"
        "Updating a policy chunk takes effect when the index is rebuilt.\n"
        "The response retains the precise policy ID.\n"
        "Low similarity allows the agent to decline unsupported questions.\n"
        "The refund-risk task uses a trained classifier because it estimates a probability from past outcomes.",
    ]
    (DOCS / "rag_report.md").write_text("\n\n".join(report) + "\n")
    (DOCS / "rag_results.json").write_text(json.dumps(totals, indent=2))


if __name__ == "__main__":
    run()
