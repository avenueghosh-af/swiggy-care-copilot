import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.data import PROCESSED
from src.features import build_features
from src.train import model_features

RISK_THRESHOLD = json.loads(Path("models/risk_threshold.json").read_text())


@lru_cache
def load_model(version):
    if version not in {"v1", "v2"}:
        raise ValueError("Expected model version v1 or v2.")
    return joblib.load(f"models/model_{version}.pkl")


@lru_cache
def segments():
    return pd.read_csv(PROCESSED / "customer_segments.csv").set_index("customer_id").segment


def _probabilities(orders):
    features = build_features(orders)
    features["segment"] = features.customer_id.map(segments()).fillna(-1).astype(int)
    model = load_model("v2")
    inputs = model_features(features).reindex(columns=model["columns"], fill_value=0)
    return model["estimator"].predict_proba(inputs)[:, 1]


def predict_one(order_dict):
    return float(_probabilities(pd.DataFrame([order_dict]))[0])


def predict_batch(input_csv, output_csv):
    orders = pd.read_csv(input_csv)
    probabilities = _probabilities(orders)
    pd.DataFrame({"order_id": orders.order_id, "probability": probabilities,
                  "flag": probabilities >= RISK_THRESHOLD}).to_csv(output_csv, index=False)
    return probabilities
