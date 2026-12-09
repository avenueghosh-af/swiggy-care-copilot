import pandas as pd

from src.data import DOCS, PROCESSED

MEMBERSHIP = {"Basic": 0, "Silver": 1, "Gold": 2}
NOMINAL = ["city_tier", "cuisine_category", "payment_mode", "weather"]


def build_features(df):
    features = df.copy()
    dates = pd.to_datetime(features["order_date"], format="%Y-%m-%d")
    features["order_month"] = dates.dt.month
    features["order_dayofweek"] = dates.dt.dayofweek
    features["is_weekend"] = dates.dt.dayofweek >= 5
    features["delay_min"] = features.actual_delivery_min - features.promised_eta_min
    features["delay_ratio"] = features.delay_min / features.promised_eta_min
    features["value_per_item"] = features.order_value_inr / features.items_count
    features["distance_band"] = pd.cut(
        features.delivery_distance_km, [0, 3, 6, float("inf")],
        labels=["short", "medium", "long"], include_lowest=True,
    )
    features["membership_level_code"] = features.membership_level.map(MEMBERSHIP)
    return features.join(pd.get_dummies(features[NOMINAL], dtype=int))


def run():
    features = build_features(pd.read_csv(PROCESSED / "orders_clean.csv"))
    assert features.distance_band.notna().all()
    features.to_csv(PROCESSED / "orders_features.csv", index=False)
    with (DOCS / "data_audit.md").open("a") as report:
        report.write(
            "\n## Feature choices\n\nDistance bands end at 3 km, 6 km and infinity. "
            "Basic, Silver and Gold use codes 0, 1 and 2. Alphabetical encoding would put Gold before Silver. "
            "These codes preserve membership progression. Model scalers fit on training folds so held-out "
            "values do not determine the scale. The brief computes cleaning and segmentation statistics "
            "across all rows, a known evaluation simplification.\n"
        )


if __name__ == "__main__":
    run()
