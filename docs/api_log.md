# Local API and prediction timings

```sh
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

GET /health returned {"status": "ok", "model_version": "v2"} in 5.62 ms.

## /predict-risk, request 1

HTTP 200 in 24.48 ms.

Request

```json
{
  "order_id": "ORD001627",
  "customer_id": "C0878",
  "order_date": "2026-03-16",
  "order_hour": 22,
  "city": "Mumbai",
  "city_tier": "Metro",
  "cuisine_category": "Biryani",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 864,
  "delivery_distance_km": 3.0,
  "promised_eta_min": 33,
  "actual_delivery_min": 57,
  "restaurant_rating": 3.4,
  "customer_age": 29.0,
  "customer_tenure_days": 654,
  "orders_last_90d": 4,
  "avg_order_value_inr": 766,
  "is_high_value_order": true
}
```

Response

```json
{
  "probability": 0.23873278498649597,
  "threshold": 0.2,
  "flag": true
}
```

## /predict-risk, request 2

HTTP 200 in 11.44 ms.

Request

```json
{
  "order_id": "ORD001259",
  "customer_id": "C0788",
  "order_date": "2026-06-17",
  "order_hour": 14,
  "city": "Jaipur",
  "city_tier": "Tier-2",
  "cuisine_category": "North Indian",
  "membership_level": "Gold",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 276,
  "delivery_distance_km": 6.5,
  "promised_eta_min": 44,
  "actual_delivery_min": 55,
  "restaurant_rating": 4.1,
  "customer_age": 21.0,
  "customer_tenure_days": 633,
  "orders_last_90d": 21,
  "avg_order_value_inr": 337,
  "is_high_value_order": false
}
```

Response

```json
{
  "probability": 0.04567180573940277,
  "threshold": 0.2,
  "flag": false
}
```

## /predict-risk, request 3

HTTP 422 in 1.49 ms.

Request

```json
{
  "order_id": "ORD001627",
  "customer_id": "C0878",
  "order_date": "2026-03-16",
  "order_hour": 22,
  "city": "Mumbai",
  "city_tier": "Metro",
  "cuisine_category": "Biryani",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 0,
  "order_value_inr": 864,
  "delivery_distance_km": 3.0,
  "promised_eta_min": 33,
  "actual_delivery_min": 57,
  "restaurant_rating": 3.4,
  "customer_age": 29.0,
  "customer_tenure_days": 654,
  "orders_last_90d": 4,
  "avg_order_value_inr": 766,
  "is_high_value_order": true
}
```

Response

```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": [
        "body",
        "items_count"
      ],
      "msg": "Input should be greater than 0",
      "input": 0,
      "ctx": {
        "gt": 0
      }
    }
  ]
}
```

## /triage, request 1

HTTP 200 in 4407.46 ms.

Request

```json
{
  "text": "My order has not arrived and it is late"
}
```

Response

```json
{
  "category": "late_delivery",
  "confidence": 0.9950383305549622
}
```

## /triage, request 2

HTTP 200 in 14.36 ms.

Request

```json
{
  "text": "UPI debited and order not confirmed"
}
```

Response

```json
{
  "category": "payment_failure",
  "confidence": 0.9724161028862
}
```

## /triage, request 3

HTTP 422 in 1.56 ms.

Request

```json
{
  "text": "   "
}
```

Response

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body",
        "text"
      ],
      "msg": "Value error, Enter a ticket message.",
      "input": "   ",
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

## /ask, request 1

HTTP 200 in 40.10 ms.

Request

```json
{
  "session_id": "demo",
  "message": "ORD000266 was delivered very late"
}
```

Response

```json
{
  "answer": "Order ORD000266 was delivered in 134 minutes against a promised 30 minutes. The delay was 104 minutes. Wallet credit is INR 100. [P01]",
  "trace": [
    {
      "thought": "Validate that the requested order exists.",
      "action": "get_order_details",
      "action_input": "ORD000266",
      "observation": {
        "order_id": "ORD000266",
        "city": "Bengaluru",
        "payment_mode": "UPI",
        "promised_eta_min": 30,
        "actual_delivery_min": 134,
        "order_value_inr": 406,
        "membership_level": "Gold",
        "delay_min": 104
      }
    },
    {
      "thought": "Calculate the wallet credit under policy P01.",
      "action": "check_delay_compensation",
      "action_input": "ORD000266",
      "observation": {
        "delay_min": 104,
        "amount_inr": 100,
        "policy_id": "P01"
      }
    }
  ]
}
```

## /ask, request 2

HTTP 200 in 38.04 ms.

Request

```json
{
  "session_id": "demo",
  "message": "What compensation will I get?"
}
```

Response

```json
{
  "answer": "Order ORD000266 was delivered in 134 minutes against a promised 30 minutes. The delay was 104 minutes. Wallet credit is INR 100. [P01]",
  "trace": [
    {
      "thought": "Validate that the requested order exists.",
      "action": "get_order_details",
      "action_input": "ORD000266",
      "observation": {
        "order_id": "ORD000266",
        "city": "Bengaluru",
        "payment_mode": "UPI",
        "promised_eta_min": 30,
        "actual_delivery_min": 134,
        "order_value_inr": 406,
        "membership_level": "Gold",
        "delay_min": 104
      }
    },
    {
      "thought": "Calculate the wallet credit under policy P01.",
      "action": "check_delay_compensation",
      "action_input": "ORD000266",
      "observation": {
        "delay_min": 104,
        "amount_inr": 100,
        "policy_id": "P01"
      }
    }
  ]
}
```

## /ask, request 3

HTTP 422 in 5.30 ms.

Request

```json
{
  "session_id": "demo",
  "message": "   "
}
```

Response

```json
{
  "detail": "Enter a message and session ID."
}
```

## Batch versus single

| Item | orders | total ms | ms per order |
| --- | --- | --- | --- |
| Single calls | 100 | 872.07844 | 8.7207844 |
| One batch | 4000 | 29.473822 | 0.0073684555 |

Maximum in-memory difference across 100 matched orders: 0.
Use batch mode to prepare a nightly proactive review queue.
Use a single call during chat when a support agent needs an immediate estimate.
The batch shares preprocessing overhead across the entire order file.
