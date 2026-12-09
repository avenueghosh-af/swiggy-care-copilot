# Refund risk results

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


## Split and baseline

| refund_requested | train | test |
| --- | --- | --- |
| 0 | 2858 | 715 |
| 1 | 342 | 85 |

Always predicting no request gives 89.38% accuracy. It misses every positive case. Accuracy hides that failure because most orders have no request.

## Untuned models

| Item | precision | recall | F1 | ROC_AUC | TN | FP | FN | TP | CV_AUC | CV_SD | Train_CV_gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic regression | 0.9 | 0.21176471 | 0.34285714 | 0.79011107 | 713 | 2 | 67 | 18 | 0.76364091 | 0.024502085 | 0.025241512 |
| Random forest | 0.94117647 | 0.18823529 | 0.31372549 | 0.7404854 | 714 | 1 | 69 | 16 | 0.72516995 | 0.017474569 | 0.27483005 |
| XGBoost | 0.62962963 | 0.2 | 0.30357143 | 0.69286713 | 705 | 10 | 68 | 17 | 0.71690792 | 0.03111702 | 0.28309208 |

A positive train-to-CV gap indicates overfitting. The table reports its size for each model.

## Tuning

| Item | precision | recall | F1 | ROC_AUC | TN | FP | FN | TP | CV_AUC | combinations | parameters |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tuned forest | 0.94117647 | 0.18823529 | 0.31372549 | 0.77661868 | 714 | 1 | 69 | 16 | 0.75999028 | 9 | {'max_depth': 8, 'min_samples_leaf': 8} |
| Tuned XGBoost | 0.94736842 | 0.21176471 | 0.34615385 | 0.79651995 | 714 | 1 | 67 | 18 | 0.77469194 | 8 | {'subsample': 0.7, 'max_depth': 2, 'learning_rate': 0.03} |

Tuned XGBoost wins by training cross-validation ROC AUC. ROC AUC evaluates ranking across thresholds without allowing the majority class to dominate as it does with accuracy.

## Threshold costs

| Item | precision | recall | F1 | ROC_AUC | TN | FP | FN | TP | Cost INR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 0.3877551 | 0.44705882 | 0.41530055 | 0.79651995 | 655 | 60 | 47 | 38 | 6540 |
| 0.3 | 0.60465116 | 0.30588235 | 0.40625 | 0.79651995 | 698 | 17 | 59 | 26 | 7335 |
| 0.4 | 0.95238095 | 0.23529412 | 0.37735849 | 0.79651995 | 714 | 1 | 65 | 20 | 7815 |
| 0.5 | 0.94736842 | 0.21176471 | 0.34615385 | 0.79651995 | 714 | 1 | 67 | 18 | 8055 |

Selected 0.2. Choosing this threshold on the test set is required by the brief and can make the reported savings optimistic.

## Regularization and interpretation

- l1 using liblinear: 24 zeros. Features removed: order_value_inr, delivery_distance_km, promised_eta_min, customer_age, customer_tenure_days, is_high_value_order, order_month, order_dayofweek, is_weekend, delay_ratio, value_per_item, membership_level_code, city_tier_Metro, city_tier_Tier-2, cuisine_category_North Indian, cuisine_category_South Indian, payment_mode_Card, payment_mode_Cash on Delivery, payment_mode_Wallet, weather_Clear, weather_Rain, segment_0, segment_1, segment_2.
- l2 using liblinear: 0 zeros. Features removed: none.

Untuned forest out-of-bag accuracy: 0.904375.

| Item | Impurity | Permutation AUC drop |
| --- | --- | --- |
| delay_ratio | 0.10970193 | 0.044468943 |
| delay_min | 0.10958017 | 0.038395722 |
| actual_delivery_min | 0.086843553 | 0.017565611 |
| delivery_distance_km | 0.058592274 | 0.0033163307 |
| value_per_item | 0.056394998 | -0.0057778692 |
| restaurant_rating | 0.054463271 | 0.014815302 |
| customer_tenure_days | 0.053570374 | -0.00095104895 |
| order_value_inr | 0.05331648 | -0.0044919786 |
| avg_order_value_inr | 0.050903531 | -0.0010563554 |
| promised_eta_min | 0.046724153 | -0.0042772522 |

Delays and delivery times are plausible signals because they affect the care experience. Features with negligible or negative test permutation gain here: value_per_item, customer_tenure_days, order_value_inr, avg_order_value_inr, promised_eta_min.

## Fairness

| Item | n | positive | flagged | recall | precision | FPR |
| --- | --- | --- | --- | --- | --- | --- |
| Metro | 634 | 67 | 0.10883281 | 0.44776119 | 0.43478261 | 0.068783069 |
| Tier-2 | 166 | 18 | 0.1746988 | 0.44444444 | 0.27586207 | 0.14189189 |

| Item | absolute gap |
| --- | --- |
| flagged | 0.065865988 |
| recall | 0.0033167496 |
| precision | 0.15892054 |
| FPR | 0.073108823 |

Gaps above 0.10 warrant review before operational use. The smaller Tier-2 positive count makes this indicative only. Collect more representative examples and check group recall again.
