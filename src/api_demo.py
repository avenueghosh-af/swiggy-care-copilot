import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

import numpy as np
import pandas as pd

from src.data import DOCS, PROCESSED, TARGET, table
from src.predict import predict_batch, predict_one

LOCAL_HTTP = build_opener(ProxyHandler({}))
COMMAND = "python -m uvicorn app:app --host 127.0.0.1 --port 8000"


def request(endpoint, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(f"http://127.0.0.1:8000{endpoint}", data=body,
                  headers={"Content-Type": "application/json"})
    start = perf_counter()
    try:
        response = LOCAL_HTTP.open(req, timeout=60)
    except HTTPError as error:
        response = error
    with response:
        result = json.load(response)
        status = response.status
    return status, result, (perf_counter() - start) * 1000


def run():
    clean_file = PROCESSED / "orders_clean.csv"
    orders = pd.read_csv(clean_file).drop(columns=TARGET)
    records = orders.to_dict("records")
    report = ["# Local API and prediction timings", f"```sh\n{COMMAND}\n```"]
    status, result, elapsed = request("/health")
    assert status == 200 and result["model_version"] == "v2"
    report.append(f"GET /health returned {json.dumps(result)} in {elapsed:.2f} ms.")
    cases = {
        "/predict-risk": [records[0], records[1], dict(records[0], items_count=0)],
        "/triage": [{"text": "My order has not arrived and it is late"},
                    {"text": "UPI debited and order not confirmed"}, {"text": "   "}],
        "/ask": [{"session_id": "demo", "message": "ORD000266 was delivered very late"},
                 {"session_id": "demo", "message": "What compensation will I get?"},
                 {"session_id": "demo", "message": "   "}],
    }
    for endpoint, requests in cases.items():
        for idx, payload in enumerate(requests, 1):
            status, result, elapsed = request(endpoint, payload)
            assert status == (422 if idx == 3 else 200), (endpoint, result)
            report.append(f"## {endpoint}, request {idx}\n\nHTTP {status} in {elapsed:.2f} ms.\n\n"
                          f"Request\n\n```json\n{json.dumps(payload, indent=2)}\n```\n\n"
                          f"Response\n\n```json\n{json.dumps(result, indent=2)}\n```")
    predict_one(records[0])
    start = perf_counter()
    single = [predict_one(record) for record in records[:100]]
    one_ms = (perf_counter() - start) * 1000
    with TemporaryDirectory() as temp:
        start = perf_counter()
        output = Path(temp) / "scores.csv"
        batch = predict_batch(clean_file, output)
        batch_ms = (perf_counter() - start) * 1000
        delta = float(np.max(np.abs(single - batch[:100])))
        assert delta <= 1e-9
        assert np.max(np.abs(pd.read_csv(output).probability - batch)) <= 1e-6
    timings = pd.DataFrame({"orders": [100, len(orders)], "total ms": [one_ms, batch_ms],
                            "ms per order": [one_ms/100, batch_ms/len(orders)]},
                           index=["Single calls", "One batch"])
    report.extend(["## Batch versus single", table(timings),
                   f"Maximum in-memory difference across 100 matched orders: {delta:.3g}.\n"
                   "Use batch mode to prepare a nightly proactive review queue.\n"
                   "Use a single call during chat when a support agent needs an immediate estimate.\n"
                   "The batch shares preprocessing overhead across the entire order file."])
    (DOCS / "api_log.md").write_text("\n\n".join(report) + "\n")


if __name__ == "__main__":
    run()
