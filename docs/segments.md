## Customer segmentation

| K | Inertia | Silhouette |
| --- | --- | --- |
| 2 | 1473.6338 | 0.53369363 |
| 3 | 465.90615 | 0.70004859 |
| 4 | 362.44799 | 0.58247036 |
| 5 | 305.30219 | 0.57698705 |
| 6 | 260.35691 | 0.49184334 |

K=3 has the highest silhouette. Its inertia is 465.91, and seeking the lowest inertia alone would favor additional clusters by construction.

| segment | orders_last_90d | avg_order_value_inr | customer_tenure_days | Customers | Refund rate | Name |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2.2213115 | 325.94809 | 60.986339 | 366 | 0.11407407 | Occasional higher spend |
| 1 | 14.004854 | 278.58495 | 704.57282 | 412 | 0.099040307 | Frequent lower spend |
| 2 | 5.1222222 | 740.0037 | 510.99259 | 270 | 0.12777778 | Frequent higher spend |
