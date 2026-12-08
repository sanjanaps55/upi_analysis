"""Questions 1-4: can the proposed 0.4% UPI merchant fee cover the estimated cost?

Uses data/raw/upi_payment_size.csv (Dataful dataset 24392) when present, otherwise the
August-September 2026 merchant rows copied from that dataset's preview page.

The fee has NOT started (postponed; no official date), so every revenue figure is
"what it would raise at this month's payment volumes".
"""

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FULL_FILE = ROOT / "data" / "raw" / "upi_payment_size.csv"
PREVIEW_FILE = ROOT / "data" / "clean" / "upi_size_preview.csv"

COST_CR = 20_700.0  # industry estimate for merchant payments, not an audited figure
RATE = 0.004
COST_GROWTH = [0.0, 0.10]  # assumed

# Q2 is NOT yet measured. full_fee_share = share of above-Rs 2,000 merchant value that
# pays the full 0.4%. Base is roughly Thurro's estimated chargeable pool (Rs 3.4 lakh
# crore a month); low and high are judgement. cap_loss = revenue lost to the Rs 300 cap.
# Flat Rs 5 and 0.02% categories are left out until the category file is added.
CASES = {
    "low": {"full_fee_share": 0.40, "cap_loss": 0.06},
    "base": {"full_fee_share": 0.53, "cap_loss": 0.03},
    "high": {"full_fee_share": 0.65, "cap_loss": 0.01},
}


def load_merchant_months() -> pd.DataFrame:
    path = FULL_FILE if FULL_FILE.exists() else PREVIEW_FILE
    df = pd.read_csv(path)
    df = df[df.transaction_type.str.strip() == "P2M"].copy()
    start_year = df.fiscal_year.str[:4].astype(int)
    month = pd.to_datetime(df.month.str.strip(), format="%B").dt.month
    df["period"] = (start_year + (month < 4)).astype(str) + "-" + month.astype(str).str.zfill(2)
    df["above"] = df.transaction_size.str.strip().str.startswith("Above")

    total = df.groupby("period")[["value", "volume"]].sum()
    above = df[df.above].groupby("period")[["value", "volume"]].sum()
    out = above.join(total, lsuffix="_above", rsuffix="_all").sort_index()

    # Check against the NPCI totals already in the project.
    npci = pd.read_csv(ROOT / "data" / "clean" / "upi_p2p_p2m.csv")
    npci = npci[npci.type == "P2M"].set_index("month")
    both = out.join(npci, how="inner")
    gap = ((both.value_all / both.value_cr - 1).abs()).max()
    vol_gap = ((both.volume_all / both.volume_mn - 1).abs()).max()
    assert len(both) and gap < 0.01 and vol_gap < 0.01, f"size file disagrees with NPCI totals ({gap:.1%}, {vol_gap:.1%})"

    print(f"Source: {path.name} ({len(out)} months, {len(both)} checked against NPCI totals)")
    return out


def annual_growth(months: pd.DataFrame) -> tuple[float, str]:
    """Year-on-year growth over the latest 3 months, if the history allows it."""
    latest = months.index[-3:]
    year_ago = [f"{int(p[:4]) - 1}{p[4:]}" for p in latest]
    if len(latest) == 3 and all(p in months.index for p in year_ago):
        g = months.loc[latest, "value_above"].sum() / months.loc[year_ago, "value_above"].sum() - 1
        return g, "above-Rs 2,000 merchant value"
    # RBI Payment Systems Report (Dec 2024), para 5.12: 478.55 crore merchant payments of
    # Rs 2,000 and above in calendar 2024. Compared with the latest month's count, taking
    # mid-2024 (July) as the midpoint of that year. This is growth in count, not value.
    monthly_2024_mn = 478.55 * 10 / 12
    year, month = (int(x) for x in months.index[-1].split("-"))
    elapsed = ((year - 2024) * 12 + month - 6.5) / 12
    g = (months.volume_above.iloc[-1] / monthly_2024_mn) ** (1 / elapsed) - 1
    return g, "above-Rs 2,000 merchant payment count, RBI 2024 average to latest month"


def build_tables():
    months = load_merchant_months()
    period = months.index[-1]
    m = months.loc[period]
    growth, growth_basis = annual_growth(months)

    q1 = pd.DataFrame([{
        "month": period,
        "payments_above_2000_crore": m.volume_above / 10,
        "share_of_merchant_payments_pct": m.volume_above / m.volume_all * 100,
        "value_above_2000_lakh_crore": m.value_above / 1e5,
        "share_of_merchant_value_pct": m.value_above / m.value_all * 100,
        "average_payment_rupees": m.value_above * 10 / m.volume_above,
    }])

    rows = []
    for name, a in CASES.items():
        revenue = 12 * m.value_above * a["full_fee_share"] * RATE * (1 - a["cap_loss"])
        multiple = COST_CR / revenue
        row = {
            "case": name,
            **a,
            "annual_revenue_cr": revenue,
            "cost_covered_pct": revenue / COST_CR * 100,
            "gap_cr": revenue - COST_CR,
            "payments_needed_per_month_crore": m.volume_above * multiple / 10,
            "value_needed_per_month_lakh_crore": m.value_above * multiple / 1e5,
        }
        for cg in COST_GROWTH:
            net = (1 + growth) / (1 + cg)
            years = 0.0 if multiple <= 1 else (math.log(multiple) / math.log(net) if net > 1 else None)
            row[f"years_to_break_even_cost_growth_{int(cg * 100)}pct"] = years
        rows.append(row)
    q34 = pd.DataFrame(rows)

    needed = COST_CR / (12 * m.value_above * RATE * (1 - CASES["base"]["cap_loss"]))
    return q1, q34, needed, growth, growth_basis


def main() -> None:
    q1, q34, needed, growth, growth_basis = build_tables()
    print("\nQ1\n", q1.round(2).T.to_string(header=False))
    print("\nQ2-Q4 (Q2 shares are assumed)\n", q34.round(2).T.to_string(header=False))
    print(f"\nShare of above-Rs 2,000 value that must pay the full fee to cover cost: {needed:.0%}")
    print(f"Growth used: {growth:.1%} a year, from {growth_basis}")

    with pd.ExcelWriter(ROOT / "outputs" / "questions_1_to_4.xlsx", engine="openpyxl") as w:
        q1.to_excel(w, sheet_name="Q1 payments above 2000", index=False)
        q34.to_excel(w, sheet_name="Q2-Q4 revenue and break-even", index=False)


if __name__ == "__main__":
    main()
