# Ticket classification

| Item | text | cleaned |
| --- | --- | --- |
| 0 | I was promised a refund but nothing has come back to my account, very disappointed!!! | i was promised a refund but nothing has come back to my account very disappointed |
| 1 | GOT PANEER INSTEAD OF CHICKEN, WRONG ITEM DELIVERED, THIS IS URGENT | got paneer instead of chicken wrong item delivered this is urgent |
| 2 | CARD WAS CHARGED AND THE APP SAYS PAYMENT PENDING, THIS IS URGENT | card was charged and the app says payment pending this is urgent |
| 3 | incomplete order delivered, the raita is absent https://help.example.com/t/6474 | incomplete order delivered the raita is absent |
| 4 | order delayed by almost an hour, nobody is updating me, thanks | order delayed by almost an hour nobody is updating me thanks |

| category | count |
| --- | --- |
| refund_status | 150 |
| wrong_or_missing_item | 150 |
| payment_failure | 150 |
| late_delivery | 150 |
| app_or_account | 150 |
| food_quality | 150 |

Porter stemming groups variants without a dictionary lookup. For example, unlike standard lemma spellings, Porter turns delivery into deliveri, policy into polici, and account-related words such as verification into verif when present. This helps group vocabulary for routing.

| Item | vocabulary | rows | cols | percent_zero |
| --- | --- | --- | --- | --- |
| Bag of Words | 170 | 900 | 170 | 96.12549 |
| TF-IDF | 170 | 900 | 170 | 96.12549 |

Manual TF-IDF for come in ticket 0: (1/5) × ln(900/25) = 0.71670379.

| Item | TF-IDF |
| --- | --- |
| come | 0.71670379 |
| promis | 0.56268214 |
| account | 0.522548 |
| disappoint | 0.50794298 |
| refund | 0.38851647 |

## TF-IDF

| Item | precision | recall | f1-score | support |
| --- | --- | --- | --- | --- |
| app_or_account | 0.90322581 | 0.93333333 | 0.91803279 | 30 |
| food_quality | 1 | 0.93333333 | 0.96551724 | 30 |
| late_delivery | 0.93548387 | 0.96666667 | 0.95081967 | 30 |
| payment_failure | 0.9375 | 1 | 0.96774194 | 30 |
| refund_status | 1 | 0.9 | 0.94736842 | 30 |
| wrong_or_missing_item | 0.93548387 | 0.96666667 | 0.95081967 | 30 |
| accuracy | 0.95 | 0.95 | 0.95 | 0.95 |
| macro avg | 0.95194892 | 0.95 | 0.95004995 | 180 |
| weighted avg | 0.95194892 | 0.95 | 0.95004995 | 180 |

| Item | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 28 | 0 | 1 | 1 | 0 | 0 |
| food_quality | 1 | 28 | 0 | 0 | 0 | 1 |
| late_delivery | 1 | 0 | 29 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 1 | 27 | 1 |
| wrong_or_missing_item | 0 | 0 | 1 | 0 | 0 | 29 |

## MLP

| Item | precision | recall | f1-score | support |
| --- | --- | --- | --- | --- |
| app_or_account | 0.9375 | 1 | 0.96774194 | 30 |
| food_quality | 1 | 0.96666667 | 0.98305085 | 30 |
| late_delivery | 1 | 0.96666667 | 0.98305085 | 30 |
| payment_failure | 1 | 1 | 1 | 30 |
| refund_status | 0.96551724 | 0.93333333 | 0.94915254 | 30 |
| wrong_or_missing_item | 0.96774194 | 1 | 0.98360656 | 30 |
| accuracy | 0.97777778 | 0.97777778 | 0.97777778 | 0.97777778 |
| macro avg | 0.97845986 | 0.97777778 | 0.97776712 | 180 |
| weighted avg | 0.97845986 | 0.97777778 | 0.97776712 | 180 |

| Item | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 30 | 0 | 0 | 0 | 0 | 0 |
| food_quality | 0 | 29 | 0 | 0 | 1 | 0 |
| late_delivery | 1 | 0 | 29 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 0 | 28 | 1 |
| wrong_or_missing_item | 0 | 0 | 0 | 0 | 0 | 30 |

## Loss by epoch

AdamW uses learning rate 0.003. Dropout 0.2 limits reliance on individual hidden units.

| Item | training loss |
| --- | --- |
| 10 | 1.4742322 |
| 20 | 0.90385437 |
| 30 | 0.44642821 |
| 40 | 0.22343163 |
| 50 | 0.14628662 |
| 60 | 0.10465968 |
| 70 | 0.086103573 |
| 80 | 0.067727096 |
| 90 | 0.055329137 |
| 100 | 0.051284388 |

Loss goes from 1.47423 at epoch 10 to 0.05128 at epoch 100. Training accuracy is 0.996 and test accuracy is 0.978, which gives the observed train-to-test gap for this synthetic corpus.

| Item | TF-IDF | MLP |
| --- | --- | --- |
| app_or_account | 0.91803279 | 0.96774194 |
| food_quality | 0.96551724 | 0.98305085 |
| late_delivery | 0.95081967 | 0.98305085 |
| payment_failure | 0.96774194 | 1 |
| refund_status | 0.94736842 | 0.94915254 |
| wrong_or_missing_item | 0.95081967 | 0.98360656 |
| macro avg | 0.95004995 | 0.97776712 |

| Item | model | ticket | true | predicted | cause |
| --- | --- | --- | --- | --- | --- |
| 0 | MLP | Cancelled my order last week and the money has not returned, also they packed the wrong item and forgot the extra side, this is urgent!!! | refund_status | wrong_or_missing_item | A second complaint may have obscured the primary issue. |
| 1 | MLP | cancelled my order last week and the money has not returned, also the app crashes every time I open the cart, thanks order #ORD000755 @support #worstservice | refund_status | app_or_account | A second complaint may have obscured the primary issue. |
| 2 | MLP | The food was cold and tasted stale when it arrived, also i was promised a refund but nothing has come back to my account, this is urgent!!! | food_quality | refund_status | A second complaint may have obscured the primary issue. |
| 3 | MLP | the delivery partner is taking forever and the tracker is stuck, also the promo code field does not load and the screen goes blank | late_delivery | app_or_account | A second complaint may have obscured the primary issue. |
| 4 | TF-IDF | refund shows processed but I have not received it in my bank, also transaction declined error but balance reduced, thanks | refund_status | payment_failure | A second complaint may have obscured the primary issue. |

Routing uses MLP, chosen by held-out macro-F1 as required. This comparison uses the test set for selection and can therefore be optimistic.
