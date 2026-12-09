import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.data import DOCS, PROCESSED, TARGET, table

FIELDS = ["orders_last_90d", "avg_order_value_inr", "customer_tenure_days"]


def run():
    orders = pd.read_csv(PROCESSED / "orders_features.csv")
    customers = orders.drop_duplicates("customer_id").set_index("customer_id")[FIELDS].copy()
    scaler = StandardScaler()
    scaled = scaler.fit_transform(customers)
    models = {}
    scores = []
    for k in range(2, 7):
        model = KMeans(n_clusters=k, random_state=42, n_init=10).fit(scaled)
        models[k] = model
        scores.append((k, model.inertia_, silhouette_score(scaled, model.labels_)))
    scores = pd.DataFrame(scores, columns=["K", "Inertia", "Silhouette"]).set_index("K")
    k = scores.Silhouette.idxmax()
    model = models[k]
    customers["segment"] = model.labels_
    mapping = customers["segment"]
    orders = orders.join(mapping, on="customer_id")
    orders.to_csv(PROCESSED / "orders_model.csv", index=False)
    mapping.to_csv(PROCESSED / "customer_segments.csv")
    joblib.dump({"scaler": scaler, "model": model}, "models/segmenter.pkl")
    profiles = customers.groupby("segment")[FIELDS].mean()
    profiles["Customers"] = customers.groupby("segment").size()
    profiles["Refund rate"] = orders.groupby("segment")[TARGET].mean()
    profiles["Name"] = [
        f"{'Frequent' if row.orders_last_90d >= customers.orders_last_90d.median() else 'Occasional'} "
        f"{'higher spend' if row.avg_order_value_inr >= customers.avg_order_value_inr.median() else 'lower spend'}"
        for row in profiles.itertuples()
    ]
    (DOCS / "segments.md").write_text(
        f"## Customer segmentation\n\n{table(scores)}\n\n"
        f"K={k} has the highest silhouette. Its inertia is {scores.loc[k, 'Inertia']:.2f}, "
        "and seeking the lowest inertia alone would favor additional clusters by construction.\n\n"
        f"{table(profiles)}\n"
    )


if __name__ == "__main__":
    run()
