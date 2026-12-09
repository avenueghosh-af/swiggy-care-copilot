import json
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from src.data import DOCS, PROCESSED, TARGET, table


def model_features(frame):
    features = frame.select_dtypes(include=["number", "bool"]).drop(columns=[TARGET, "segment"], errors="ignore")
    return features.join(pd.get_dummies(frame.segment, dtype=int).add_prefix("segment_")).astype(float)


def metrics(y, p, threshold=0.5):
    decisions = p >= threshold
    precision, recall, f1, _ = precision_recall_fscore_support(
        y, decisions, average="binary", zero_division=0
    )
    tn, fp, fn, tp = confusion_matrix(y, decisions, labels=[0, 1]).ravel()
    return dict(precision=precision, recall=recall, F1=f1, ROC_AUC=roc_auc_score(y, p),
                TN=int(tn), FP=int(fp), FN=int(fn), TP=int(tp))


def run():
    orders = pd.read_csv(PROCESSED / "orders_model.csv")
    features = model_features(orders)
    x, test, y, truth = train_test_split(features, orders[TARGET], test_size=0.2,
                                         stratify=orders[TARGET], random_state=42)
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    logistic = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, random_state=42))
    forest = RandomForestClassifier(n_estimators=100, oob_score=True, random_state=42, n_jobs=1)
    boosted = XGBClassifier(n_estimators=100, random_state=42, n_jobs=1)
    base = {"Logistic regression": logistic, "Random forest": forest, "XGBoost": boosted}
    results = {}
    for name, model in base.items():
        scores = cross_validate(model, x, y, cv=cv, scoring="roc_auc", return_train_score=True)
        model.fit(x, y)
        mean = scores["test_score"].mean()
        results[name] = dict(metrics(truth, model.predict_proba(test)[:, 1]), CV_AUC=mean,
                             CV_SD=scores["test_score"].std(), Train_CV_gap=scores["train_score"].mean()-mean)
    searches = {
        "Tuned forest": GridSearchCV(forest, {"max_depth": [4, 8, None], "min_samples_leaf": [2, 8, 16]},
                                    cv=cv, scoring="roc_auc"),
        "Tuned XGBoost": RandomizedSearchCV(boosted, {"max_depth": [2, 3, 5], "learning_rate": [0.03, 0.08, 0.15],
                                                      "subsample": [0.7, 0.9, 1.0]},
                                           n_iter=8, cv=cv, scoring="roc_auc", random_state=42),
    }
    tuning = {}
    for name, search in searches.items():
        search.fit(x, y)
        tuning[name] = dict(metrics(truth, search.best_estimator_.predict_proba(test)[:, 1]),
                            CV_AUC=search.best_score_, combinations=len(search.cv_results_["params"]),
                            parameters=str(search.best_params_))
    best_base = max(base, key=lambda name: results[name]["CV_AUC"])
    champion_name = max(searches, key=lambda name: searches[name].best_score_)
    champion = searches[champion_name].best_estimator_
    probabilities = champion.predict_proba(test)[:, 1]
    costs = pd.DataFrame({t: metrics(truth, probabilities, t) for t in [.2, .3, .4, .5]}).T
    costs["Cost INR"] = 15*costs.FP + 120*costs.FN
    threshold = float(costs["Cost INR"].idxmin())
    Path("models/risk_threshold.json").write_text(json.dumps(threshold))
    records = []
    for version, name, model, report in [
        ("v1", best_base, base[best_base], results[best_base]),
        ("v2", champion_name, champion, tuning[champion_name]),
    ]:
        path = f"models/model_{version}.pkl"
        joblib.dump({"estimator": model, "columns": list(x.columns)}, path, compress=3)
        records.append(dict(file=path, data="data/processed/orders_model.csv", type=name,
                            parameters=str(model.get_params() if version == "v1" else searches[name].best_params_),
                            ROC_AUC=report["ROC_AUC"], F1=report["F1"], date=str(date.today())))
    Path("models/model_registry.md").write_text("# Model registry\n\n" + table(pd.DataFrame(records)) + "\n")
    regularization = {}
    for penalty in ["l1", "l2"]:
        fitted = make_pipeline(StandardScaler(), LogisticRegression(
            l1_ratio=float(penalty == "l1"), solver="liblinear", C=0.1, random_state=42
        )).fit(x, y)
        zero = np.asarray(x.columns)[fitted.steps[-1][1].coef_.ravel() == 0]
        regularization[penalty] = f"{len(zero)} zeros. Features removed: {', '.join(zero) or 'none'}."
    importance = pd.Series(forest.feature_importances_, index=x.columns).nlargest(10).to_frame("Impurity")
    perm = permutation_importance(forest, test, truth, scoring="roc_auc", n_repeats=10, random_state=42)
    importance["Permutation AUC drop"] = pd.Series(perm.importances_mean, index=x.columns)
    weak = importance.index[importance["Permutation AUC drop"] <= 0.001]
    groups = {}
    for name, indices in orders.loc[test.index].groupby("city_tier").groups.items():
        mask = test.index.isin(indices)
        values = metrics(truth[mask], probabilities[mask], threshold)
        groups[name] = dict(n=int(mask.sum()), positive=int(truth[mask].sum()),
                            flagged=float((probabilities[mask] >= threshold).mean()),
                            recall=values["recall"], precision=values["precision"],
                            FPR=values["FP"] / (values["FP"] + values["TN"]))
    fairness = pd.DataFrame(groups).T
    measures = ["flagged", "recall", "precision", "FPR"]
    gaps = (fairness.loc["Metro", measures] - fairness.loc["Tier-2", measures]).abs()
    counts = pd.DataFrame({"train": y.value_counts(), "test": truth.value_counts()})
    report = [
        "# Refund risk results", (DOCS / "segments.md").read_text(),
        "## Split and baseline", table(counts),
        f"Always predicting no request gives {(truth == 0).mean():.2%} accuracy. "
        "It misses every positive case. Accuracy hides that failure because most orders have no request.",
        "## Untuned models", table(pd.DataFrame(results).T),
        "A positive train-to-CV gap indicates overfitting. The table reports its size for each model.",
        "## Tuning", table(pd.DataFrame(tuning).T),
        f"{champion_name} wins by training cross-validation ROC AUC. ROC AUC evaluates ranking across "
        "thresholds without allowing the majority class to dominate as it does with accuracy.",
        "## Threshold costs", table(costs),
        f"Selected {threshold:g}. Choosing this threshold on the test set is required by the brief "
        "and can make the reported savings optimistic.",
        "## Regularization and interpretation", "\n".join(f"- {name} using liblinear: {value}" for name, value in regularization.items()),
        f"Untuned forest out-of-bag accuracy: {forest.oob_score_:.6f}.", table(importance),
        "Delays and delivery times are plausible signals because they affect the care experience. "
        f"Features with negligible or negative test permutation gain here: {', '.join(weak) or 'none'}.",
        "## Fairness", table(fairness), table(gaps.rename("absolute gap")),
        "Gaps above 0.10 warrant review before operational use. The smaller Tier-2 positive count "
        "makes this indicative only. Collect more representative examples and check group recall again.",
    ]
    (DOCS / "modelling_report.md").write_text("\n\n".join(report) + "\n")
    (DOCS / "risk_results.json").write_text(json.dumps({"champion": champion_name,
        "metrics": tuning[champion_name], "threshold": threshold, "fairness_gaps": gaps.to_dict()}, indent=2))


if __name__ == "__main__":
    run()
