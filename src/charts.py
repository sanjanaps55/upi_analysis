"""Build the 4 PNG charts in outputs/charts/ from the cleaned data and MDR model.

01_upi_growth.png    -- monthly volume with average ticket size on a second axis
02_p2p_vs_p2m.png    -- P2M share of volume vs value over time
03_mdr_segment.png   -- MDR-affected segment: share of transactions vs share of value (headline)
04_scenarios.png     -- annual MDR revenue by switching rate, vs the Rs 20,700 cr operating cost
"""

from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import pandas as pd

from mdr_model import build_sizing_table, build_switching_table, OPERATING_COST_CR

ROOT = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT / "outputs" / "charts"
SOURCE_NOTE = "Source: NPCI UPI Ecosystem / Product Statistics, Apr 2024-Oct 2026 (see docs/data_issues.md)"


def _con() -> duckdb.DuckDBPyConnection:
    return duckdb.connect()


def chart_01_growth() -> None:
    df = _con().execute(
        """
        SELECT month, volume_mn, value_cr * 10 / volume_mn AS avg_ticket_rupees
        FROM read_csv_auto(?)
        ORDER BY month
        """,
        [str(ROOT / "data/clean/upi_monthly.csv")],
    ).fetchdf()

    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(df["month"], df["volume_mn"], color="#1f4e79", linewidth=2, label="Monthly volume")
    ax1.set_xlabel("Month")
    ax1.set_ylabel("Volume (million transactions)", color="#1f4e79")
    ax1.tick_params(axis="y", labelcolor="#1f4e79")
    ax1.set_xticks(df["month"][::3])
    ax1.set_xticklabels(df["month"][::3], rotation=45, ha="right")

    ax2 = ax1.twinx()
    ax2.plot(df["month"], df["avg_ticket_rupees"], color="#c0392b", linewidth=2, linestyle="--", label="Avg ticket size")
    ax2.set_ylabel("Average ticket size (Rs)", color="#c0392b")
    ax2.tick_params(axis="y", labelcolor="#c0392b")

    plt.title("UPI volume keeps growing while the average ticket size shrinks\n(Apr 2024 - Oct 2026)")
    fig.text(0.01, 0.01, SOURCE_NOTE, fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "01_upi_growth.png", dpi=150)
    plt.close(fig)


def chart_02_p2p_vs_p2m() -> None:
    df = _con().execute(
        """
        WITH totals AS (
            SELECT month, SUM(volume_mn) AS total_volume_mn, SUM(value_cr) AS total_value_cr
            FROM read_csv_auto(?) GROUP BY month
        )
        SELECT p.month,
               100.0 * p.volume_mn / t.total_volume_mn AS p2m_volume_share_pct,
               100.0 * p.value_cr / t.total_value_cr AS p2m_value_share_pct
        FROM read_csv_auto(?) p JOIN totals t ON p.month = t.month
        WHERE p.type = 'P2M'
        ORDER BY p.month
        """,
        [str(ROOT / "data/clean/upi_p2p_p2m.csv")] * 2,
    ).fetchdf()

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["month"], df["p2m_volume_share_pct"], color="#1f4e79", linewidth=2, label="P2M share of volume")
    ax.plot(df["month"], df["p2m_value_share_pct"], color="#c0392b", linewidth=2, label="P2M share of value")
    ax.set_xlabel("Month")
    ax.set_ylabel("Share of total UPI (%)")
    ax.set_xticks(df["month"][::3])
    ax.set_xticklabels(df["month"][::3], rotation=45, ha="right")
    ax.set_ylim(0, 100)
    ax.legend()
    plt.title("Merchant payments (P2M) lead on volume but not on value\n(P2M consistently ~63% of transactions, ~30% of rupee value)")
    fig.text(0.01, 0.01, SOURCE_NOTE, fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "02_p2p_vs_p2m.png", dpi=150)
    plt.close(fig)


def chart_03_mdr_segment() -> None:
    sizing = build_sizing_table()
    base = sizing.loc["base"]

    # P2M total (Jul-Sep 2026) vs the >Rs2,000 (MDR-eligible) slice, base-case assumption.
    p2m_volume_mn, p2m_value_cr = _con().execute(
        """
        SELECT AVG(volume_mn), AVG(value_cr) FROM read_csv_auto(?)
        WHERE type = 'P2M' AND month IN ('2026-07','2026-08','2026-09')
        """,
        [str(ROOT / "data/clean/upi_p2p_p2m.csv")],
    ).fetchone()

    volume_share_pct = base["v_gt2000_volume_mn"] / p2m_volume_mn * 100
    value_share_pct = base["v_gt2000_value_cr"] / p2m_value_cr * 100

    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(
        ["Share of P2M\ntransactions", "Share of P2M\nvalue"],
        [volume_share_pct, value_share_pct],
        color=["#1f4e79", "#c0392b"],
    )
    for bar, val in zip(bars, [volume_share_pct, value_share_pct]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 1, f"{val:.0f}%", ha="center", fontweight="bold")
    ax.set_ylabel("Share of P2M (%)")
    ax.set_ylim(0, 60)
    plt.title("The MDR hits a small slice of transactions but a bigger slice of value\n(base-case assumption: payments above Rs 2,000, Jul-Sep 2026)")
    fig.text(0.01, 0.01, SOURCE_NOTE + " + docs/assumptions.md (s_value/s_volume, base case)", fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "03_mdr_segment.png", dpi=150)
    plt.close(fig)


def chart_04_scenarios() -> None:
    sizing = build_sizing_table()
    switching = build_switching_table(sizing)

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(
        [f"{r:.0f}%" for r in switching["switch_rate_pct"]],
        switching["annual_mdr_revenue_left_cr"],
        color="#1f4e79",
    )
    for bar, val in zip(bars, switching["annual_mdr_revenue_left_cr"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 200, f"Rs {val:,.0f} cr", ha="center", fontsize=9)
    ax.axhline(OPERATING_COST_CR, color="#c0392b", linestyle="--", linewidth=2)
    ax.text(0, OPERATING_COST_CR + 300, f"UPI operating cost: Rs {OPERATING_COST_CR:,.0f} cr/year", color="#c0392b", fontsize=9)
    ax.set_xlabel("Share of affected payments that switch away from UPI")
    ax.set_ylabel("Annual MDR revenue (Rs crore)")
    plt.title("More switching means less revenue -- the fee could partly defeat itself\n(base-case assumptions; 53% = LocalCircles stated-intent survey ceiling)")
    fig.text(0.01, 0.01, SOURCE_NOTE + " + docs/assumptions.md (base case)", fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "04_scenarios.png", dpi=150)
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    chart_01_growth()
    chart_02_p2p_vs_p2m()
    chart_03_mdr_segment()
    chart_04_scenarios()
    for f in sorted(CHARTS_DIR.glob("*.png")):
        print(f"Wrote {f.relative_to(ROOT)} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
