# Assumptions

Used by `src/questions_1_to_4.py`. Measured inputs are the merchant payment-size figures for
September 2026. The fee has not started.

| Assumption | Low | Base | High | Why |
|---|---|---|---|---|
| Share of value above ₹2,000 paying 0.4% | 40% | 53% | 65% | Base is roughly Thurro's chargeable pool of ₹3.4 lakh crore a month; low and high are judgement |
| Revenue lost to the ₹300 cap | 6% | 3% | 1% | Judgement: no data on very large payments |

| Other input | Value | Note |
|---|---|---|
| Annual cost | ₹20,700 crore | Industry estimate for merchant payments, not audited |
| Growth in large merchant payments | about 21% a year | Count, from the RBI 2024 average to September 2026 |
| Cost growth | 0% and 10% a year | Two scenarios |
| Avoidance | 0%, 10%, 30%, 53% | Scenarios, not predictions |

Flat ₹5 and 0.02% fees are left out. Break-even assumes the average payment size and the share
paying the full fee stay the same.

Sources:
- https://thurro.com/the-upi-mdr-pool-is-about-%E2%82%B91000-crore-a-month-and-two-thirds-of-it-sits-where-nobody-can-see-it/
- https://www.millenniumpost.in/business/upi-fee-why-govt-is-putting-a-price-on-big-merchant-payments-676217
