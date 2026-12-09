# Care agent

## Routing rules

| Item | Condition | Action |
| --- | --- | --- |
| 0 | Empty text or malformed ID | Reject before tools |
| 1 | Valid order ID or remembered ID with delay/compensation follow-up | Order lookup, then compensation if found |
| 2 | Known order with explicit risk request | Also estimate refund risk |
| 3 | Policy intent without order ID | Search policy sections and apply similarity guard |
| 4 | Recall question | Use stored facts or vector recall |

## Scripted session

| Item | turn | message | answer | tools | words | dropped | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | Hi, I am Aarav from Pune. | Hello! I can check an order, explain compensation, or look up a care policy. [CARE] |  | 21 | False |  |
| 1 | 2 | My order ORD000266 was very late. | Order ORD000266 was delivered in 134 minutes against a promised 30 minutes. The delay was 104 minutes. Wallet credit is INR 100. [P01] | get_order_details, check_delay_compensation | 50 | False | 1 (0.1524) |
| 2 | 3 | Will I get any compensation for it? | Order ORD000266 was delivered in 134 minutes against a promised 30 minutes. The delay was 104 minutes. Wallet credit is INR 100. [P01] | get_order_details, check_delay_compensation | 80 | False | 2 (0.1132); 1 (0.0451) |
| 3 | 4 | Also what is the refund timeline for UPI? | Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02] | search_policy | 133 | False | 2 (0.2707); 3 (0.2178) |
| 4 | 5 | Can I use two promo codes next time? | Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08] | search_policy | 147 | True | 2 (0.2399); 3 (0.1533) |
| 5 | 6 | How do I change my registered mobile number? | The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09] | search_policy | 130 | True | 5 (0.2203); 2 (0.1347) |
| 6 | 7 | Do Gold members get free delivery? | Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11] | search_policy | 115 | True | 2 (0.1921); 3 (0.1879) |
| 7 | 8 | The app freezes on the cart page. | For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10] | search_policy | 148 | True | 2 (0.1882); 7 (0.1296) |
| 8 | 9 | What is the cancellation fee after the restaurant accepts? | An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07] | search_policy | 131 | True | 4 (0.3241); 7 (0.3065) |
| 9 | 10 | Is Cash on Delivery allowed for a 2500 rupee order? | Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06] | search_policy | 134 | True | 7 (0.4200); 9 (0.2303) |
| 10 | 11 | Remind me which order I complained about and what is my name? | Your name is Aarav. The order you mentioned was ORD000266. [MEMORY] |  | 150 | True | 2 (0.4922); 3 (0.1880) |
| 11 | 12 | What did I ask earlier about changing my number? | Earlier, on turn 6, you asked: How do I change my registered mobile number? [MEMORY] |  | 140 | True | 6 (0.5552); 11 (0.3059) |

Turn 3 uses the order ID from key facts. Turn 11 uses the stored order ID and name. Turn 12's response uses vector recall. The top results were 6 (0.5552); 11 (0.3059).

## Scenario evaluation

| Item | message | tools | expected | delay_and_credit | answer | matches |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 'ORD000266 was delivered so late, what do I get?' | get_order_details, check_delay_compensation | (104, 100) | (104, 100) | Order ORD000266 was delivered in 134 minutes against a promised 30 minutes. The delay was 104 minutes. Wallet credit is INR 100. [P01] | True |
| 1 | 'Order ORD000047 arrived late' | get_order_details, check_delay_compensation | (58, 50) | (58, 50) | Order ORD000047 was delivered in 99 minutes against a promised 41 minutes. The delay was 58 minutes. Wallet credit is INR 50. [P01] | True |
| 2 | 'ORD000009 reached after a long wait' | get_order_details, check_delay_compensation | (30, 50) | (30, 50) | Order ORD000009 was delivered in 67 minutes against a promised 37 minutes. The delay was 30 minutes. Wallet credit is INR 50. [P01] | True |
| 3 | 'ORD000001 was a bit late' | get_order_details, check_delay_compensation | (29, 0) | (29, 0) | Order ORD000001 was delivered in 60 minutes against a promised 31 minutes. The delay was 29 minutes. Wallet credit is INR 0. [P01] | True |
| 4 | 'ORD000002 was fine, just checking the status' | get_order_details, check_delay_compensation | (8, 0) | (8, 0) | Order ORD000002 was delivered in 37 minutes against a promised 29 minutes. The delay was 8 minutes. Wallet credit is INR 0. [P01] | True |
| 5 | 'ORD999999 never reached me' | get_order_details | not found | None | Order ORD999999 was not found. Please check the order ID. | True |
| 6 | 'Where is ORD00026?' |  | invalid | None | Please provide an order ID with ORD followed by exactly six digits. | True |
| 7 | 'How long does a card refund take?' | search_policy | P02 | None | Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02] | True |
| 8 | '   ' |  | invalid | None | Please enter a message so I can help. | True |

## Agent organization

One agent owns the short care conversation.
The tool dispatch order is explicit and testable.
One session keeps the context for compensation and policy questions together.
I would split the agent if workflows required separate ownership or permission boundaries.
An order agent would pass validated order details and a compensation result.
A policy agent would return policy IDs and grounded excerpts to the responding agent.
