"""Export an import-ready Excel workbook for the optional Power BI dashboard.

Power BI Desktop is a Windows GUI app with no reliable scriptable file format, so this
does not attempt to generate a .pbix. Instead it produces one clean workbook
(powerbi/upi_mdr_powerbi_data.xlsx) with every table the dashboard needs, already
computed from the same cleaned data and model used elsewhere in this repo
(src/clean.py, src/mdr_model.py). See powerbi/README.md for the exact build steps.
"""

from pathlib import Path

import duckdb
import pandas as pd

from mdr_model import build_sizing_table, build_switching_table

ROOT = Path(__file__).resolve().parent.parent
POWERBI_DIR = ROOT / "powerbi"


def load_clean_tables() -> dict[str, pd.DataFrame]:
    con = duckdb.connect()
    return {
        "upi_monthly": con.execute(
            "SELECT * FROM read_csv_auto(?) ORDER BY month",
            [str(ROOT / "data/clean/upi_monthly.csv")],
        ).fetchdf(),
        "upi_p2p_p2m": con.execute(
            "SELECT * FROM read_csv_auto(?) ORDER BY month, type",
            [str(ROOT / "data/clean/upi_p2p_p2m.csv")],
        ).fetchdf(),
        "upi_ticket_size": con.execute(
            "SELECT * FROM read_csv_auto(?) ORDER BY month, bucket",
            [str(ROOT / "data/clean/upi_ticket_size.csv")],
        ).fetchdf(),
    }


def build_mdr_sizing_with_shares() -> pd.DataFrame:
    """mdr_sizing, plus each scenario's share of P2M total (for the headline chart)."""
    sizing = build_sizing_table().reset_index()

    con = duckdb.connect()
    p2m_volume_mn, p2m_value_cr = con.execute(
        """
        SELECT AVG(volume_mn), AVG(value_cr) FROM read_csv_auto(?)
        WHERE type = 'P2M' AND month IN ('2026-07','2026-08','2026-09')
        """,
        [str(ROOT / "data/clean/upi_p2p_p2m.csv")],
    ).fetchone()

    sizing["p2m_total_volume_mn"] = p2m_volume_mn
    sizing["p2m_total_value_cr"] = p2m_value_cr
    sizing["volume_share_of_p2m_pct"] = sizing["v_gt2000_volume_mn"] / p2m_volume_mn * 100
    sizing["value_share_of_p2m_pct"] = sizing["v_gt2000_value_cr"] / p2m_value_cr * 100
    return sizing


def main() -> None:
    POWERBI_DIR.mkdir(exist_ok=True)

    tables = load_clean_tables()
    sizing = build_mdr_sizing_with_shares()
    switching = build_switching_table(build_sizing_table())

    out_path = POWERBI_DIR / "upi_mdr_powerbi_data.xlsx"
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        tables["upi_monthly"].to_excel(writer, sheet_name="upi_monthly", index=False)
        tables["upi_p2p_p2m"].to_excel(writer, sheet_name="upi_p2p_p2m", index=False)
        tables["upi_ticket_size"].to_excel(writer, sheet_name="upi_ticket_size", index=False)
        sizing.to_excel(writer, sheet_name="mdr_sizing", index=False)
        switching.to_excel(writer, sheet_name="switching_scenarios", index=False)

    print(f"Wrote {out_path.relative_to(ROOT)}")
    for name, df in {**tables, "mdr_sizing": sizing, "switching_scenarios": switching}.items():
        print(f"  {name}: {len(df)} rows, {len(df.columns)} cols")


if __name__ == "__main__":
    main()
