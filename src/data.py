from pathlib import Path
import platform

import numpy as np
import pandas as pd

RAW = Path("data/raw")
PROCESSED = Path("data/processed")
DOCS = Path("docs")
TARGET = "refund_requested"


def read_orders(path):
    return pd.read_csv(path)


def read_tickets(path):
    return pd.read_csv(path)


def audit_orders(df):
    return {
        "shape": df.shape,
        "dtypes": df.dtypes,
        "missing": df.isna().sum(),
        "duplicates": int(df.duplicated().sum()),
        "describe": df.describe(),
    }


def fences(values):
    q1, q3 = values.quantile([0.25, 0.75])
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def clean_orders(df):
    clean = df.drop_duplicates().copy()
    clean["order_date"] = pd.to_datetime(clean["order_date"], format="%d-%m-%Y")
    for name in ["restaurant_rating", "customer_age"]:
        clean[name] = clean[name].fillna(clean[name].median())
    low, high = fences(clean["order_value_inr"])
    clean["is_high_value_order"] = ~clean["order_value_inr"].between(low, high)
    return clean


def table(frame):
    if isinstance(frame, pd.Series):
        frame = frame.to_frame()
    frame = frame.rename_axis(frame.index.name or "Item").reset_index()
    def row(values):
        formatted = [f"{v:.8g}" if isinstance(v, float) else str(v) for v in values]
        return "| " + " | ".join(v.replace("|", "\\|").replace("\n", " ") for v in formatted) + " |"
    return "\n".join([row(frame.columns), row(["---"] * len(frame.columns)),
                       *(row(record) for record in frame.itertuples(index=False, name=None))])


def run():
    raw = read_orders(RAW / "orders.csv")
    audit = audit_orders(raw)
    clean = clean_orders(raw)
    assert len(clean) == 4000 and clean.order_id.is_unique and not clean.isna().any().any()
    PROCESSED.mkdir(parents=True, exist_ok=True)
    clean.to_csv(PROCESSED / "orders_clean.csv", index=False)
    stats = pd.DataFrame({"dtype": audit["dtypes"].astype(str), "missing": audit["missing"]})
    audit_text = (
        f"# Order data audit\n\nPython {platform.python_version()}, NumPy {np.__version__}, "
        f"pandas {pd.__version__}. Raw shape {audit['shape']}, with {audit['duplicates']} exact "
        f"duplicate rows. Cleaned shape {clean.shape}.\n\n{table(stats)}\n\n"
        f"## Numeric profile\n\n{table(audit['describe'] .T)}\n\n"
        f"Dates use DD-MM-YYYY. Median rating ({clean.restaurant_rating.median()}) and age "
        f"({clean.customer_age.median()}) preserve typical values and limit sensitivity to extremes. "
        f"The cleaned data has {clean.is_high_value_order.sum()} price outliers under the IQR rule. "
        "We keep and flag them because a large purchase can be legitimate.\n"
    )
    (DOCS / "data_audit.md").write_text(audit_text)
    names = ["order_value_inr", "delivery_distance_km", "actual_delivery_min", "restaurant_rating"]
    summary = raw[names].quantile([0, 0.25, 0.5, 0.75, 1]).T
    for name in names:
        low, high = fences(raw[name])
        summary.loc[name, "IQR outliers"] = int(((raw[name] < low) | (raw[name] > high)).sum())
    skew = raw[names].skew()
    extreme = skew.abs().idxmax()
    correlations = raw.select_dtypes("number").corr()[TARGET].sort_values(key=abs, ascending=False)
    sections = [f"# Exploratory findings\n\nAll summaries use the raw orders.\n\n{table(summary)}",
                f"{extreme} has the largest absolute sample skew ({skew[extreme]:.3f}).",
                f"## Correlation with refund requests\n\n{table(correlations)}"]
    for group in ["city_tier", "payment_mode", "weather"]:
        rates = raw.groupby(group)[TARGET].mean().mul(100).rename("refund rate (%)")
        sections.append(f"## Refund rate by {group}\n\n{table(rates)}")
    (DOCS / "eda_findings.md").write_text("\n\n".join(sections) + "\n")
    print(audit_text)


if __name__ == "__main__":
    run()
