# Assumptions

NPCI does not publish, as a monthly series: the share of P2M transactions above ₹2,000 (by
value or volume), the share of that segment belonging to exempt small merchants, the share
going to flat-₹5 categories, or the revenue lost to the ₹300 cap. Every parameter below is
therefore an explicit **low / base / high** assumption, not a number read off a report. Each
has a stated reason. `src/mdr_model.py` is the only place these numbers are used, and the
Excel/README outputs always show the full range, never a single point estimate.

## Inputs taken directly from the cleaned NPCI data (not assumptions)

- **P2M value and volume, Jul–Sep 2026 average** (query 6 in `sql/analysis.sql`): the last
  3 full months before the planned 15 Oct 2026 start (since postponed).
  - Volume: 15,236.99 Mn/month
  - Value: ₹8,96,307 crore/month
- **UPI operating cost**: ₹20,700 crore/year (PolicyCircle, cited in the build spec — not
  independently re-verified in this build).
- **LocalCircles switching figure**: 53% of respondents said they would move away from UPI
  for payments above ₹3,000 if large merchants faced MDR (Inc42, cited in the build spec).
  Treated as a stated-intent survey ceiling, not a behavioural forecast — see
  `docs/summary.md` / README limitations.

## s_value — share of average monthly P2M value from transactions above ₹2,000

| Low | Base | High |
|---|---|---|
| 25% | 35% | 45% |

**Reasoning:** No NPCI series gives this directly (see `docs/data_issues.md`). The one public
anchor is NPCI CEO Dilip Asbe's September 2026 statement that ~96% of *all* UPI transactions
(P2P + P2M combined) are below ₹2,000 by volume. P2M's average ticket size in the cleaned data
is only ~₹603 (Oct 2026: ₹9,70,693 cr / 16,094 Mn x 10), well under ₹2,000, so most P2M
transactions by *count* are small. But a transaction above ₹2,000 contributes disproportionately
more *value* than a typical sub-₹2,000 QR payment, so the value share of the >₹2,000 bucket is
assumed well above its volume share. 35% is a mid-range judgment call, not a measured figure —
treat the whole row as a sensitivity assumption.

## s_volume — share of average monthly P2M volume from transactions above ₹2,000

| Low | Base | High |
|---|---|---|
| 5% | 10% | 15% |

**Reasoning:** Used only for the "transactions lost per month" output, not for revenue. Set
below the all-UPI 4% blended figure's complement would suggest for P2P-heavy traffic, but above
a naive share, because P2M's smaller average ticket means a smaller fraction of its *volume*
clears ₹2,000 than P2P's does. Same caveat as s_value: a judgment call bounded by the one public
data point, not a direct measurement.

## e — share of P2M value (>₹2,000) received by exempt small merchants (UPI QR, <₹1 lakh/month)

| Low | Base | High |
|---|---|---|
| 2% | 5% | 10% |

**Reasoning:** A merchant capped at ₹1 lakh/month (~₹3,300/day) can only process a handful of
individual payments above ₹2,000 before hitting that monthly ceiling, so this exempt group's
*share of the >₹2,000 value pool* should be small relative to larger, unexempted merchants. No
NPCI breakdown exists by merchant size, so this stays a bounded guess.

## f — share of P2M value (>₹2,000) going to flat-₹5 categories (railways, telecom, insurance, fuel)

| Low | Base | High |
|---|---|---|
| 3% | 6% | 10% |

**Reasoning:** Insurance premiums and some fuel/utility bills regularly exceed ₹2,000; railway
and telecom bills above ₹2,000 are less common. No category-level, value-bucketed NPCI data
exists to size this precisely. The same `f` is applied to both the value-based reduction in the
main formula and (as a simplification, since no separate count-based category data exists) to
the volume used for the flat-₹5 revenue add-on — documented here rather than silently assumed.

## c — revenue reduction from the ₹300 cap (payments ≥ ₹75,000, since 0.4% × ₹75,000 = ₹300)

| Low | Base | High |
|---|---|---|
| 1% | 3% | 6% |

**Reasoning:** UPI P2M payments at or above ₹75,000 are a small tail of an already-small
>₹2,000 segment (large one-off payments — bulk bill payments, big-ticket retail, school/college
fees). No NPCI data gives this tail's size, so it is bounded low.

## How low/base/high combine

- **Low revenue bound:** `s_value` = low, `e`/`f`/`c` = high (smallest MDR-eligible value pool,
  most exemptions/reductions).
- **Base case:** all parameters at their base value.
- **High revenue bound:** `s_value` = high, `e`/`f`/`c` = low (largest MDR-eligible value pool,
  fewest exemptions/reductions).

This keeps the low and high bounds internally consistent (every factor pulls the same
direction) rather than mixing an optimistic value share with a pessimistic exemption share.

## GST

18% GST is added on top of the computed MDR revenue to show the merchant's total cost
(`merchant_total_cost_cr = mdr_revenue_cr * 1.18`). GST-registered merchants can claim this as
input tax credit (StudyCafe, cited in the build spec) — it is a pass-through cost for them, not
a net cost, and is reported separately from NPCI's MDR revenue for that reason.

## Switching scenarios

Applied to the **base case** annual revenue and base-case >₹2,000 value/volume only (not to the
low/high bounds, to keep the scenario table readable). Switch rates: 0%, 10%, 30%, 53% (the
LocalCircles figure, explicitly treated in the README/summary as an upper bound from a stated-
intent survey, not a forecast).
