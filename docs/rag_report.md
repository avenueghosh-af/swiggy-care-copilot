# Policy retrieval

Section chunks: 12. Fixed chunks: 15. Largest cosine discrepancy: 6.66e-16 over 25 pairs.

Fixed boundaries can truncate a qualification or separate it from the main rule. Examples:

> '# Care Policy Handbook\n\n## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or'

> ' more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.\n\n## P02 - Refund Timelines\nApproved refunds go back to the original paym'

> 'ent method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was pl'

| Item | hit@1 | hit@3 |
| --- | --- | --- |
| section | 9/12 (75.0%) | 12/12 (100.0%) |
| fixed | 10/12 (83.3%) | 11/12 (91.7%) |
| keyword | 5/12 (41.7%) | 8/12 (66.7%) |

| Item | question | expected | section | fixed | fixed_policies | keyword | score | notes | answer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | My food reached after an hour, do I get anything for the wait? | P01 | P04 | F05 | P03, P04 | P04 | 0.49440477 | Embedding ranked wording about Food Quality Complaints highest. The top 200-character chunk lacks the matching section text. | Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04] |
| 1 | How long until the money is back in my bank account after cancelling? | P02 | P05 | F03 | P02 | P05 | 0.53107115 | Embedding ranked wording about Failed Payments with Amount Deducted highest. | If money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference. [P05] |
| 2 | They forgot to include my raita | P03 | P03 | F04 | P02, P03 | P01 | 0.28147475 | Vocabulary absent from matching policy: forgot, include, raita | A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03] |
| 3 | The biryani was stone cold and soggy when it arrived | P04 | P04 | F05 | P03, P04 | P04 | 0.2869513 |  | Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04] |
| 4 | Amount debited from my UPI but the order did not go through | P05 | P05 | F06 | P04, P05 | P02 | 0.54996066 | Vocabulary absent from matching policy: debited, did, upi | If money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference. [P05] |
| 5 | Can I pay by cash for a 3000 rupee order? | P06 | P06 | F08 | P06, P07 | P01 | 0.60820216 | Vocabulary absent from matching policy: order, pay, rupee | Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06] |
| 6 | I changed my mind right after placing the order, any charge? | P07 | P07 | F09 | P07 | P07 | 0.42341834 |  | An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07] |
| 7 | Can I use two coupons together? | P08 | P08 | F10 | P07, P08 | P01 | 0.52818569 | Vocabulary absent from matching policy: coupons, use | Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08] |
| 8 | I got a new SIM and need to update my registered number | P09 | P09 | F11 | P08, P09 | P09 | 0.54250246 |  | The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09] |
| 9 | The app freezes whenever I open the cart | P10 | P10 | F13 | P10, P11 | P10 | 0.59901352 |  | For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10] |
| 10 | Do Gold members pay delivery fee on small orders? | P11 | P11 | F08 | P06, P07 | P11 | 0.73375726 | The top 200-character chunk lacks the matching section text. | Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11] |
| 11 | Nobody solved my issue for three days, who do I talk to? | P12 | P03 | F15 | P12 | P02 | 0.32598873 | Embedding ranked wording about Missing or Wrong Items highest. | A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03] |
| 12 | What is the capital of Australia? |  | P11 | F05 | P03, P04 | P01 | 0.008365023 |  | No policy found for this question. |
| 13 | Recommend a good laptop under 60000 rupees |  | P10 | F11 | P08, P09 | P01 | 0.13822515 |  | No policy found for this question. |
| 14 | How do I invest in mutual funds? |  | P01 | F13 | P10, P11 | P01 | 0.076880597 |  | No policy found for this question. |

MIN_SCORE = 0.1382261, just above the largest of the three out-of-scope scores. All three were refused. In-scope correct citations: 9/12. In-scope refusals: 0/12. These same questions informed the threshold, so this is a development check.

## Retrieval versus fine-tuning

The handbook is authoritative.
Refund timelines and delay thresholds may change.
Updating a policy chunk takes effect when the index is rebuilt.
The response retains the precise policy ID.
Low similarity allows the agent to decline unsupported questions.
The refund-risk task uses a trained classifier because it estimates a probability from past outcomes.
