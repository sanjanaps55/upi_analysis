"""Turn the raw NPCI JSON in data/raw/ into tidy monthly CSVs in data/clean/.

Cleaning rules (from the build spec):
- Every value is already in Rs crore and every volume already in millions (NPCI's own
  units for these two endpoints match the target schema, so no unit conversion is needed
  here beyond parsing NPCI's comma/tab-formatted numbers).
- P2P + P2M volume is checked against the reported total volume for every month; any gap
  over 1% is logged to docs/data_issues.md.
- The latest 2 months in scope are flagged is_provisional = True.
"""

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"

MONTH_ABBR_TO_NUM = {
    "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
    "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12",
}
MONTH_FULL_TO_NUM = {
    "January": "01", "February": "02", "March": "03", "April": "04", "May": "05",
    "June": "06", "July": "07", "August": "08", "September": "09", "October": "10",
    "November": "11", "December": "12",
}

PROVISIONAL_MONTHS = {"2026-09", "2026-10"}


def to_number(raw: str) -> float:
    """Parse NPCI's number strings, which mix thousands commas and stray tabs."""
    cleaned = raw.replace(",", "").replace("\t", "").strip()
    return float(cleaned)


def load_p2p_p2m() -> list[dict]:
    rows = json.loads((RAW_DIR / "npci_p2p_p2m_raw.json").read_text())
    out = []
    for r in rows:
        ym = f"{r['year']}-{MONTH_ABBR_TO_NUM[r['month']]}"
        out.append({
            "month": ym,
            "total_volume_mn": to_number(r["total_volume_mn"]),
            "total_value_cr": to_number(r["total_value_cr"]),
            "p2p_volume_mn": to_number(r["p_2_p_volume_mn"]),
            "p2p_value_cr": to_number(r["p_2_p_value_cr"]),
            "p2m_volume_mn": to_number(r["p_2_m_volume_mn"]),
            "p2m_value_cr": to_number(r["p_2_m_value_cr"]),
        })
    return sorted(out, key=lambda r: r["month"])


def load_banks() -> dict:
    rows = json.loads((RAW_DIR / "npci_monthly_banks_raw.json").read_text())
    out = {}
    for r in rows:
        name, year = r["month"].split("-")
        ym = f"{year}-{MONTH_FULL_TO_NUM[name]}"
        out[ym] = int(to_number(r["no_of_banks_live_on_upi"]))
    return out


def build_upi_monthly(p2p_p2m: list[dict], banks: dict) -> list[dict]:
    rows = []
    for r in p2p_p2m:
        rows.append({
            "month": r["month"],
            "volume_mn": r["total_volume_mn"],
            "value_cr": r["total_value_cr"],
            "banks_live": banks.get(r["month"], ""),
            "is_provisional": r["month"] in PROVISIONAL_MONTHS,
        })
    return rows


def build_upi_p2p_p2m(p2p_p2m: list[dict]) -> list[dict]:
    rows = []
    for r in p2p_p2m:
        prov = r["month"] in PROVISIONAL_MONTHS
        rows.append({"month": r["month"], "type": "P2P", "volume_mn": r["p2p_volume_mn"],
                      "value_cr": r["p2p_value_cr"], "is_provisional": prov})
        rows.append({"month": r["month"], "type": "P2M", "volume_mn": r["p2m_volume_mn"],
                     "value_cr": r["p2m_value_cr"], "is_provisional": prov})
    return rows


def check_reconciliation(p2p_p2m: list[dict], issues: list[str]) -> None:
    for r in p2p_p2m:
        combined_vol = r["p2p_volume_mn"] + r["p2m_volume_mn"]
        gap_pct = abs(combined_vol - r["total_volume_mn"]) / r["total_volume_mn"] * 100
        if gap_pct > 1.0:
            issues.append(
                f"{r['month']}: P2P+P2M volume ({combined_vol:.2f} Mn) vs reported total "
                f"({r['total_volume_mn']:.2f} Mn) differ by {gap_pct:.2f}% (> 1% threshold)"
            )


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    p2p_p2m = load_p2p_p2m()
    banks = load_banks()

    issues: list[str] = []
    check_reconciliation(p2p_p2m, issues)

    monthly_rows = build_upi_monthly(p2p_p2m, banks)
    write_csv(CLEAN_DIR / "upi_monthly.csv", monthly_rows,
              ["month", "volume_mn", "value_cr", "banks_live", "is_provisional"])

    p2p_p2m_rows = build_upi_p2p_p2m(p2p_p2m)
    write_csv(CLEAN_DIR / "upi_p2p_p2m.csv", p2p_p2m_rows,
              ["month", "type", "volume_mn", "value_cr", "is_provisional"])

    # upi_ticket_size.csv: NPCI does not publish a monthly ticket-size series (see
    # docs/data_issues.md). The only public figure is a single snapshot quoted by
    # NPCI's MD & CEO, which is recorded here as one row rather than invented for
    # every month.
    ticket_size_rows = [
        {
            "month": "2026-09",
            "type": "ALL_UPI",
            "bucket": "<=2000",
            "volume_share_pct": 96.0,
            "value_share_pct": "",
        },
        {
            "month": "2026-09",
            "type": "ALL_UPI",
            "bucket": ">2000",
            "volume_share_pct": 4.0,
            "value_share_pct": "",
        },
    ]
    write_csv(CLEAN_DIR / "upi_ticket_size.csv", ticket_size_rows,
              ["month", "type", "bucket", "volume_share_pct", "value_share_pct"])

    print(f"Wrote {len(monthly_rows)} rows to data/clean/upi_monthly.csv")
    print(f"Wrote {len(p2p_p2m_rows)} rows to data/clean/upi_p2p_p2m.csv")
    print(f"Wrote {len(ticket_size_rows)} rows to data/clean/upi_ticket_size.csv (single sourced snapshot, not a full series)")

    if issues:
        print(f"{len(issues)} reconciliation issue(s) found -- see docs/data_issues.md")
        marker = "\n## Cleaning-time reconciliation checks (src/clean.py)\n\n"
        existing = (ROOT / "docs" / "data_issues.md").read_text()
        if marker.strip() not in existing:
            with (ROOT / "docs" / "data_issues.md").open("a") as f:
                f.write(marker)
                for issue in issues:
                    f.write(f"- {issue}\n")
    else:
        print("Reconciliation check passed: P2P + P2M matches the reported total within 1% for every month.")


if __name__ == "__main__":
    main()
