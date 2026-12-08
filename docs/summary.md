# Executive summary — Who pays for "free" UPI?

> **Update, December 2026:** the fee was postponed and has not started; no official date has
> been announced. The payment-size shares and revenue figures below are superseded by
> `src/questions_1_to_4.py`.

**Question.** NPCI had planned that from 15 October 2026 it would charge a 0.4% merchant fee (MDR, capped at ₹300)
on person-to-merchant UPI payments above ₹2,000 — a merchant-side fee, not a tax on UPI;
customers pay nothing. Does this small, exempt-heavy segment raise enough to fund UPI's
running cost, and is it large enough to push merchants or customers away from the rail?

**What the data shows (NPCI, Apr 2024 – Oct 2026, 31 months).** UPI volume has grown from
13.3 billion to 25.5 billion transactions a month over this window (+91%), while the average
ticket size has fallen from ~₹1,477 to ~₹1,238. P2M (merchant) payments consistently make up
~63% of transaction volume but only ~30% of rupee value — smaller, more frequent payments —
while P2P transfers carry the larger average ticket.

**Sizing the MDR.** NPCI does not publish a monthly breakdown of transactions by value
bucket, so the share of P2M volume/value above ₹2,000 is modelled as a low/base/high
assumption (documented in `docs/assumptions.md`), anchored to the one public data point
available: NPCI's CEO stating ~96% of all UPI transactions are below ₹2,000. On that basis,
the MDR-eligible slice is an estimated ~10% of P2M transactions but ~35% of P2M value in the
three months before the planned start (Jul–Sep 2026).

**Revenue estimate.** Applying the MDR rate, the ₹300 cap, the flat-₹5 rate for railways/
telecom/insurance/fuel, and an exemption for small QR merchants, the model estimates
**₹8,650 – 18,630 crore a year** (base case: **~₹13,600 crore**) — covering **42% – 90%**
of UPI's ₹20,700 crore annual operating cost (base case: **~66%**).

**Switching risk.** A LocalCircles survey found 53% of respondents would move away from UPI
above ₹3,000 if large merchants faced MDR — a stated-intent ceiling, not a forecast. Modelling
that as a switching rate against the MDR-eligible segment, annual revenue falls from ₹13,600
crore (0% switching) to ₹6,390 crore (53% switching) — operating-cost coverage falling from
~66% to ~31%. Because the fee only applies to the segment that can switch away, revenue falls
faster than the headline switching rate — the fee could partly defeat itself.

**Main limitation.** All figures above the pure volume/value totals rest on assumption ranges,
not measured NPCI data, because NPCI does not publish ticket-size buckets monthly. The data is
also aggregated nationally and monthly, and there is no post-fee data, because the fee was
postponed. October 2026 results are provisional.

**Bottom line.** The MDR likely covers a meaningful but incomplete share of UPI's running
cost even in the base case, and that coverage is sensitive to how many affected merchants or
customers actually move away — which is the single biggest unresolved question this analysis
could not answer with aggregated public data alone.
