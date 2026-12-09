import re
from functools import lru_cache

import pandas as pd

from src.data import PROCESSED
from src.predict import RISK_THRESHOLD, predict_one
from src.rag import retrieve

ORDER_ID = re.compile(r"ORD[0-9]{6}")


@lru_cache
def orders():
    return pd.read_csv(PROCESSED / "orders_clean.csv").set_index("order_id", drop=False)


def _order(order_id):
    if not isinstance(order_id, str) or not ORDER_ID.fullmatch(order_id):
        return {"error": "Please provide ORD followed by exactly six digits."}
    if order_id not in orders().index:
        return {"error": f"Order {order_id} was not found."}
    return orders().loc[order_id].to_dict()


def get_order_details(order_id):
    """Return selected order details and the difference from the promised ETA."""
    order = _order(order_id)
    if "error" in order:
        return order
    fields = ["order_id", "city", "payment_mode", "promised_eta_min",
              "actual_delivery_min", "order_value_inr", "membership_level"]
    return dict({field: order[field] for field in fields},
                delay_min=order["actual_delivery_min"] - order["promised_eta_min"])


def check_delay_compensation(order_id):
    """Return the delivery delay and wallet credit defined by policy P01."""
    details = get_order_details(order_id)
    if "error" in details:
        return details
    delay = details["delay_min"]
    amount = 100 if delay >= 60 else 50 if delay >= 30 else 0
    return {"delay_min": delay, "amount_inr": amount, "policy_id": "P01"}


def predict_refund_risk(order_id):
    """Return the refund-request probability and whether it crosses the threshold."""
    order = _order(order_id)
    if "error" in order:
        return order
    probability = predict_one(order)
    return {"probability": probability, "flag": probability >= RISK_THRESHOLD}


def search_policy(query):
    """Return the three highest-scoring sections of the synthetic policy handbook."""
    return {"results": [{"id": row["id"], "text": row["text"], "score": row["score"]}
                        for row in retrieve(query)]}
