# Order data audit

Python 3.12.16, NumPy 2.3.5, pandas 2.2.3. Raw shape (4080, 21), with 80 exact duplicate rows. Cleaned shape (4000, 22).

| Item | dtype | missing |
| --- | --- | --- |
| order_id | object | 0 |
| customer_id | object | 0 |
| order_date | object | 0 |
| order_hour | int64 | 0 |
| city | object | 0 |
| city_tier | object | 0 |
| cuisine_category | object | 0 |
| membership_level | object | 0 |
| payment_mode | object | 0 |
| weather | object | 0 |
| items_count | int64 | 0 |
| order_value_inr | int64 | 0 |
| delivery_distance_km | float64 | 0 |
| promised_eta_min | int64 | 0 |
| actual_delivery_min | int64 | 0 |
| restaurant_rating | float64 | 169 |
| customer_age | float64 | 195 |
| customer_tenure_days | int64 | 0 |
| orders_last_90d | int64 | 0 |
| avg_order_value_inr | int64 | 0 |
| refund_requested | int64 | 0 |

## Numeric profile

| Item | count | mean | std | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_hour | 4080 | 17.283333 | 3.7803918 | 10 | 14 | 18 | 20 | 23 |
| items_count | 4080 | 3.5892157 | 1.5836197 | 1 | 2 | 3 | 5 | 9 |
| order_value_inr | 4080 | 397.34387 | 370.39971 | 95 | 244.75 | 312 | 430 | 8874 |
| delivery_distance_km | 4080 | 4.1320343 | 2.3687412 | 0.4 | 2.4 | 3.7 | 5.4 | 14 |
| promised_eta_min | 4080 | 36.512255 | 9.9171783 | 15 | 29 | 35 | 42 | 80 |
| actual_delivery_min | 4080 | 50.958333 | 18.83966 | 13 | 39 | 49 | 59 | 290 |
| restaurant_rating | 3911 | 4.084045 | 0.49188411 | 2.5 | 3.7 | 4.1 | 4.4 | 5 |
| customer_age | 3885 | 40.797683 | 13.88869 | 18 | 28 | 41 | 53 | 65 |
| customer_tenure_days | 4080 | 557.57353 | 293.42154 | 3 | 417.75 | 588 | 755 | 1309 |
| orders_last_90d | 4080 | 10.91299 | 5.7750618 | 1 | 5 | 13 | 15 | 22 |
| avg_order_value_inr | 4080 | 370.72034 | 184.17425 | 156 | 262 | 298.5 | 355 | 963 |
| refund_requested | 4080 | 0.10686275 | 0.30897653 | 0 | 0 | 0 | 0 | 1 |

Dates use DD-MM-YYYY. Median rating (4.1) and age (41.0) preserve typical values and limit sensitivity to extremes. The cleaned data has 410 price outliers under the IQR rule. We keep and flag them because a large purchase can be legitimate.

## Feature choices

Distance bands end at 3 km, 6 km and infinity. Basic, Silver and Gold use codes 0, 1 and 2. Alphabetical encoding would put Gold before Silver. These codes preserve membership progression. Model scalers fit on training folds so held-out values do not determine the scale. The brief computes cleaning and segmentation statistics across all rows, a known evaluation simplification.
