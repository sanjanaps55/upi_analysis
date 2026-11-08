"""Size the UPI MDR segment and model switching scenarios.

Implements the formula from the build spec:

    Annual MDR revenue = 12 x V_{P2M>2000} x (1-e) x (1-f) x 0.004 x (1-c)

V_{P2M>2000} itself is not published monthly by NPCI, so it is derived here as
  V_{P2M>2000} = (avg monthly P2M value, Jul-Sep 2026) x s_value
using the `s_value` assumption from docs/assumptions.md. Every parameter (s_value,
s_volume, e, f, c) is a low/base/high assumption documented there -- see that file
for the reasoning and sources behind each number. Nothing here is a number read off
an NPCI report; the sizing is always reported as a range, never a single figure.
"""

from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OPERATING_COST_CR = 20_700.0  # PolicyCircle, cited in the build spec
MDR_RATE = 0.004
FLAT_FEE_RUPEES = 5.0
SWITCH_RATES = [0.0, 0.10, 0.30, 0.53]  # 53% = LocalCircles survey ceiling


@dataclass
class Assumptions:
    s_value: float   # share of P2M value (Jul-Sep 2026 avg) from transactions > Rs 2,000
    s_volume: float  # share of P2M volume (Jul-Sep 2026 avg) from transactions > Rs 2,000
    e: float         # share of that value going to exempt small (QR, <1 lakh/mo) merchants
    f: float         # share going to flat-Rs5 categories (railways/telecom/insurance/fuel)
    c: float         # revenue reduction from the Rs 300 cap (payments >= Rs 75,000)


# From docs/assumptions.md. Low/high are built so every factor pulls the same
# direction: LOW bound = smallest MDR-eligible pool + most exemptions/reductions;
# HIGH bound = largest pool + fewest exemptions/reductions.
SCENARIOS = {
    "low":  Assumptions(s_value=0.25, s_volume=0.05, e=0.10, f=0.10, c=0.06),
    "base": Assumptions(s_value=0.35, s_volume=0.10, e=0.05, f=0.06, c=0.03),
    "high": Assumptions(s_value=0.45, s_volume=0.15, e=0.02, f=0.03, c=0.01),
}


def get_p2m_base_monthly() -> tuple[float, float]:
    """Average monthly P2M value_cr and volume_mn for Jul-Sep 2026 (query 6)."""
    con = duckdb.connect()
    df = con.execute(
        """
        SELECT AVG(volume_mn) AS volume_mn, AVG(value_cr) AS value_cr
        FROM read_csv_auto(?)
        WHERE type = 'P2M' AND month IN ('2026-07', '2026-08', '2026-09')
        """,
        [str(ROOT / "data" / "clean" / "upi_p2p_p2m.csv")],
    ).fetchdf()
    return float(df.loc[0, "volume_mn"]), float(df.loc[0, "value_cr"])


def size_mdr_segment(p2m_volume_mn: float, p2m_value_cr: float, a: Assumptions) -> dict:
    """Apply the sizing formula for one set of assumptions. Returns a dict of results."""
    v_gt2000_value_cr = p2m_value_cr * a.s_value
    v_gt2000_volume_mn = p2m_volume_mn * a.s_volume

    pct_based_revenue_cr = (
        12 * v_gt2000_value_cr * (1 - a.e) * (1 - a.f) * MDR_RATE * (1 - a.c)
    )

    # Flat-Rs5 revenue, added separately (count x Rs5). Transaction count derived
    # from the volume side using the same `f` share (simplification -- see
    # docs/assumptions.md: no separate category x value-bucket data exists).
    flat_fee_txn_count = v_gt2000_volume_mn * 1_000_000 * a.f * 12
    flat_fee_revenue_cr = flat_fee_txn_count * FLAT_FEE_RUPEES / 1e7

    total_annual_revenue_cr = pct_based_revenue_cr + flat_fee_revenue_cr
    gst_cr = total_annual_revenue_cr * 0.18
    merchant_total_cost_cr = total_annual_revenue_cr + gst_cr
    share_of_cost_pct = total_annual_revenue_cr / OPERATING_COST_CR * 100

    return {
        "v_gt2000_value_cr": v_gt2000_value_cr,
        "v_gt2000_volume_mn": v_gt2000_volume_mn,
        "pct_based_revenue_cr": pct_based_revenue_cr,
        "flat_fee_revenue_cr": flat_fee_revenue_cr,
        "total_annual_revenue_cr": total_annual_revenue_cr,
        "gst_cr": gst_cr,
        "merchant_total_cost_cr": merchant_total_cost_cr,
        "share_of_operating_cost_pct": share_of_cost_pct,
    }


def build_sizing_table() -> pd.DataFrame:
    p2m_volume_mn, p2m_value_cr = get_p2m_base_monthly()
    rows = []
    for tier, a in SCENARIOS.items():
        result = size_mdr_segment(p2m_volume_mn, p2m_value_cr, a)
        rows.append({"scenario": tier, **result})
    df = pd.DataFrame(rows).set_index("scenario")
    return df


def build_switching_table(sizing: pd.DataFrame) -> pd.DataFrame:
    """Apply switching rates to the BASE case only (see docs/assumptions.md)."""
    base = sizing.loc["base"]
    rows = []
    for rate in SWITCH_RATES:
        revenue_left_cr = base["total_annual_revenue_cr"] * (1 - rate)
        monthly_volume_lost_mn = rate * base["v_gt2000_volume_mn"]
        monthly_value_lost_cr = rate * base["v_gt2000_value_cr"]
        rows.append({
            "switch_rate_pct": rate * 100,
            "upi_transactions_lost_per_month_mn": monthly_volume_lost_mn,
            "upi_value_lost_per_month_cr": monthly_value_lost_cr,
            "annual_mdr_revenue_left_cr": revenue_left_cr,
            "share_of_operating_cost_covered_pct": revenue_left_cr / OPERATING_COST_CR * 100,
        })
    return pd.DataFrame(rows)


def main() -> None:
    sizing = build_sizing_table()
    switching = build_switching_table(sizing)

    print("MDR sizing (low / base / high):")
    print(sizing[["v_gt2000_value_cr", "total_annual_revenue_cr", "share_of_operating_cost_pct"]])
    print()
    print("Switching scenarios (base case):")
    print(switching)

    # Sanity check from the build spec: the 0% switching scenario must match the base estimate.
    assert abs(switching.loc[0, "annual_mdr_revenue_left_cr"] - sizing.loc["base", "total_annual_revenue_cr"]) < 1e-6, \
        "0% switching scenario should equal the base estimate"

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    with pd.ExcelWriter(out_dir / "scenarios.xlsx", engine="openpyxl") as writer:
        sizing.reset_index().to_excel(writer, sheet_name="MDR sizing (low-base-high)", index=False)
        switching.to_excel(writer, sheet_name="Switching scenarios", index=False)

    print(f"\nWrote {out_dir / 'scenarios.xlsx'}")


if __name__ == "__main__":
    main()
