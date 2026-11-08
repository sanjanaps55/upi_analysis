"""Collect raw NPCI UPI statistics into data/raw/.

NPCI's ecosystem-statistics API (https://www.npci.org.in/api/ecosystem-statistics/...)
returns 403 Forbidden to plain scripted requests (confirmed below), so this script
first tries the direct request and, when blocked, documents that the raw files already
in data/raw/ were captured from the same JSON endpoints through a real browser session
and saved verbatim. Re-running this script does not overwrite those raw files.

Endpoints used (same data the NPCI website renders, inspected via the browser's network
panel):

1. P2P/P2M split, total volume & value (one row per month):
   https://www.npci.org.in/api/ecosystem-statistics/get-statistics
     ?product_name=UPI&tab_name=p2p-and-p2m-transactions&year={YYYY}&month={Mon}
     &page_no=1&sort_by=asc&size=10&locale=en
   -> data/raw/npci_p2p_p2m_raw.json

2. Monthly total volume/value + number of banks live on UPI:
   https://www.npci.org.in/api/product-statistic/tab/detail
     ?product_name=upi&tab_name=product-statistics-upi&year_range={FY}&excel_type=monthly
     &page_no=1&page_size=20&locale=en
   -> data/raw/npci_monthly_banks_raw.json

Ticket-size (transaction value bucket, e.g. <=500 / 500-2000 / >2000) data is NOT
published by NPCI as a monthly series on either page above. See docs/data_issues.md.
"""

import json
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

P2P_P2M_URL = (
    "https://www.npci.org.in/api/ecosystem-statistics/get-statistics"
    "?product_name=UPI&tab_name=p2p-and-p2m-transactions&year={year}&month={month}"
    "&page_no=1&sort_by=asc&size=10&locale=en"
)

MONTHLY_BANKS_URL = (
    "https://www.npci.org.in/api/product-statistic/tab/detail"
    "?product_name=upi&tab_name=product-statistics-upi&year_range={year_range}"
    "&excel_type=monthly&page_no=1&page_size=20&locale=en"
)


def try_direct_request(url: str) -> dict | None:
    """Attempt a plain scripted request. NPCI's WAF returns 403 for these (confirmed)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as exc:
        print(f"  blocked or failed: {exc}")
        return None


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Checking NPCI p2p-and-p2m-transactions endpoint...")
    probe = try_direct_request(P2P_P2M_URL.format(year=2026, month="Oct"))
    if probe is None:
        print(
            "  -> Direct scripted request blocked (403), as expected for NPCI's site. "
            "Using the raw files already saved in data/raw/, captured from the same "
            "endpoint through a real browser session on 2026-11-08."
        )
    else:
        print("  -> Direct request succeeded unexpectedly; raw files in data/raw/ are unchanged.")

    for name in ("npci_p2p_p2m_raw.json", "npci_monthly_banks_raw.json"):
        path = RAW_DIR / name
        if path.exists():
            print(f"  found {path.relative_to(RAW_DIR.parent.parent)} ({path.stat().st_size} bytes)")
        else:
            print(f"  MISSING {name} -- see docs/data_issues.md")


if __name__ == "__main__":
    main()
