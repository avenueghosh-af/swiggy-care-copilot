# Exploratory findings

All summaries use the raw orders.

| Item | 0 | 0.25 | 0.5 | 0.75 | 1 | IQR outliers |
| --- | --- | --- | --- | --- | --- | --- |
| order_value_inr | 95 | 244.75 | 312 | 430 | 8874 | 421 |
| delivery_distance_km | 0.4 | 2.4 | 3.7 | 5.4 | 14 | 106 |
| actual_delivery_min | 13 | 39 | 49 | 59 | 290 | 108 |
| restaurant_rating | 2.5 | 3.7 | 4.1 | 4.4 | 5 | 13 |

order_value_inr has the largest absolute sample skew (12.342).

## Correlation with refund requests

| Item | refund_requested |
| --- | --- |
| refund_requested | 1 |
| actual_delivery_min | 0.3343243 |
| restaurant_rating | -0.12036451 |
| order_hour | 0.076916314 |
| items_count | 0.051156873 |
| orders_last_90d | -0.033670006 |
| avg_order_value_inr | 0.033370712 |
| delivery_distance_km | 0.019707179 |
| promised_eta_min | 0.017014221 |
| customer_tenure_days | -0.015389407 |
| customer_age | -0.0061830934 |
| order_value_inr | 0.00040501992 |

## Refund rate by city_tier

| city_tier | refund rate (%) |
| --- | --- |
| Metro | 10.055521 |
| Tier-2 | 13.126492 |

## Refund rate by payment_mode

| payment_mode | refund rate (%) |
| --- | --- |
| Card | 10.949868 |
| Cash on Delivery | 12.068966 |
| UPI | 10.009058 |
| Wallet | 11.483254 |

## Refund rate by weather

| weather | refund rate (%) |
| --- | --- |
| Clear | 9.7908457 |
| Rain | 14.46863 |
