"""Build the clean tables and the Excel workbook used by the Power BI dashboard.

Writes data/clean/upi_merchant_size.csv and data/clean/upi_merchant_categories.csv, then
powerbi/upi_mdr_powerbi_data.xlsx. See powerbi/README.md for the dashboard steps.
"""

from pathlib import Path

import pandas as pd

from questions_1_to_4 import COST_CR, PREVIEW_FILE, build_tables

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
AVOID_RATES = [0.0, 0.10, 0.30, 0.53]  # share of fee revenue lost to switching (scenarios)
BANDS = {"Rupees 0-500": "1. Up to 500", "Rupees 501-2000": "2. 501 to 2,000",
         "Above 2000 Rupees": "3. Above 2,000"}


def month_start(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series + "-01").dt.date


def merchant_size() -> pd.DataFrame:
    df = pd.read_csv(PREVIEW_FILE)
    year = df.fiscal_year.str[:4].astype(int)
    month = pd.to_datetime(df.month, format="%B").dt.month
    out = pd.DataFrame({
        "month": (year + (month < 4)).astype(str) + "-" + month.astype(str).str.zfill(2),
        "band": df.transaction_size.map(BANDS),
        "volume_mn": df.volume.round(2),
        "value_cr": df.value.round(2),
    })
    assert out.band.notna().all()
    return out.sort_values(["month", "band"])


def merchant_categories() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "raw" / "npci_mcc_2026_latest.csv", dtype={"mcc": str})
    df["mcc"] = df.mcc.fillna("Others")
    df["average_payment_rupees"] = (df.value_cr * 10 / df.volume_mn).round(0)
    df["month_note"] = "2026, month unconfirmed"
    return df.sort_values("value_cr", ascending=False)


def main() -> None:
    size = merchant_size()
    categories = merchant_categories()
    size.to_csv(CLEAN / "upi_merchant_size.csv", index=False)
    categories.to_csv(CLEAN / "upi_merchant_categories.csv", index=False)

    monthly = pd.read_csv(CLEAN / "upi_monthly.csv")
    split = pd.read_csv(CLEAN / "upi_p2p_p2m.csv")
    _, revenue, _, _, _ = build_tables()
    revenue = revenue.rename(columns={"case": "scenario"})
    revenue["cost_cr"] = COST_CR
    base = revenue.set_index("scenario").loc["base", "annual_revenue_cr"]
    avoidance = pd.DataFrame({"avoided_pct": [r * 100 for r in AVOID_RATES],
                              "annual_revenue_cr": [base * (1 - r) for r in AVOID_RATES]})
    avoidance["cost_cr"] = COST_CR

    sheets = {"upi_monthly": monthly, "p2p_p2m": split, "merchant_size": size.copy(),
              "merchant_categories": categories, "revenue_scenarios": revenue,
              "avoidance_scenarios": avoidance}
    out = ROOT / "powerbi" / "upi_mdr_powerbi_data.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        for name, df in sheets.items():
            if "month" in df.columns:
                df = df.assign(month=month_start(df.month))
            df.to_excel(writer, sheet_name=name, index=False)
            print(f"{name}: {len(df)} rows")


if __name__ == "__main__":
    main()
