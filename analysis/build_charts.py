#!/usr/bin/env python3
"""
build_charts.py
Generates PNG chart assets from the SQLite database.
Output: outputs/chart_*.png
Usage: python analysis/build_charts.py
"""

import sqlite3
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH     = os.path.join(BASE_DIR, "db", "walle3_mission_analytics.sqlite")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)

BRAND_COLORS = ["#2563eb", "#16a34a", "#dc2626", "#d97706", "#7c3aed", "#0891b2"]
STYLE = {
    "figure.facecolor": "white",
    "axes.facecolor": "#f8fafc",
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "grid.linestyle": "--",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 11,
}
plt.rcParams.update(STYLE)


def save(fig, name):
    path = os.path.join(OUTPUTS_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path}")


def query(conn, sql):
    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return cols, rows


def main():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: Database not found at {DB_PATH}")
        print("Run: python sql/02_load_csv_to_sqlite.py first")
        return

    conn = sqlite3.connect(DB_PATH)
    print("Generating charts...")

    # ── Chart 1: Success Rate by Site (horizontal bar) ──
    _, rows = query(conn, """
        SELECT site_id,
               ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS sr,
               COUNT(*) AS n
        FROM fact_missions GROUP BY site_id ORDER BY sr DESC
    """)
    sites = [r[0].replace("site_","").replace("_"," ").title() for r in rows]
    srs   = [r[1] for r in rows]
    ns    = [r[2] for r in rows]
    colors = ["#16a34a" if s >= 80 else "#dc2626" for s in srs]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(sites, srs, color=colors, height=0.5, zorder=3)
    ax.axvline(80, color="#dc2626", linestyle="--", linewidth=1.5, label="Target 80%")
    for bar, sr, n in zip(bars, srs, ns):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                f"{sr}%  (n={n})", va="center", fontsize=10)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Mission Success Rate (%)")
    ax.set_title("KPI-01: Mission Success Rate by Site", fontweight="bold", pad=12)
    ax.legend()
    save(fig, "chart_success_rate_by_site.png")

    # ── Chart 2: Failure Mode Pareto ──
    _, rows = query(conn, """
        SELECT failure_reason, COUNT(*) AS cnt
        FROM fact_missions WHERE outcome IN ('FAILED','TIMEOUT','ABORTED') AND failure_reason != ''
        GROUP BY failure_reason ORDER BY cnt DESC
    """)
    labels = [r[0] for r in rows]
    counts = [r[1] for r in rows]
    total  = sum(counts)
    cum_pct = [sum(counts[:i+1])/total*100 for i in range(len(counts))]

    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax2 = ax1.twinx()
    bars = ax1.bar(labels, counts, color=BRAND_COLORS[:len(labels)], zorder=3)
    ax2.plot(labels, cum_pct, color="#1e293b", marker="o", linewidth=2, zorder=4)
    ax2.axhline(80, color="#94a3b8", linestyle=":", linewidth=1)
    ax2.set_ylabel("Cumulative %", color="#1e293b")
    ax2.set_ylim(0, 115)
    ax1.set_ylabel("Failure Count")
    ax1.set_title("Failure Mode Pareto Analysis", fontweight="bold", pad=12)
    for bar, cnt in zip(bars, counts):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                 str(cnt), ha="center", fontsize=9)
    plt.xticks(rotation=20, ha="right")
    save(fig, "chart_failure_pareto.png")

    # ── Chart 3: VLM Latency Distribution (histogram) ──
    _, rows = query(conn, "SELECT duration_ms FROM fact_inference_events WHERE outcome IN ('SUCCESS','NO_MATCH')")
    latencies = [r[0] for r in rows]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(latencies, bins=30, color=BRAND_COLORS[0], edgecolor="white", alpha=0.85, zorder=3)
    p50 = float(np.percentile(latencies, 50))
    p95 = float(np.percentile(latencies, 95))
    ax.axvline(p50, color="#16a34a", linestyle="--", linewidth=2, label=f"P50: {p50:.0f} ms")
    ax.axvline(p95, color="#dc2626", linestyle="--", linewidth=2, label=f"P95: {p95:.0f} ms")
    ax.axvline(8000, color="#d97706", linestyle=":", linewidth=1.5, label="Target P95: 8000 ms")
    ax.set_xlabel("Inference Duration (ms)")
    ax.set_ylabel("Count")
    ax.set_title("KPI-06: VLM Inference Latency Distribution", fontweight="bold", pad=12)
    ax.legend()
    save(fig, "chart_vlm_latency_distribution.png")

    # ── Chart 4: Safety Events by Type (bar) ──
    _, rows = query(conn, """
        SELECT event_type, COUNT(*) AS cnt FROM fact_safety_events
        GROUP BY event_type ORDER BY cnt DESC
    """)
    ev_labels = [r[0] for r in rows]
    ev_counts = [r[1] for r in rows]
    sev_colors = {
        "OBSTACLE_DETECTED": "#2563eb",
        "SAFETY_STOP": "#d97706",
        "STUCK_DETECTED": "#7c3aed",
        "NEAR_MISS": "#dc2626",
        "EMERGENCY_STOP": "#1e293b",
    }
    colors = [sev_colors.get(e, "#64748b") for e in ev_labels]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(ev_labels, ev_counts, color=colors, zorder=3)
    for bar, cnt in zip(bars, ev_counts):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
                str(cnt), ha="center", fontsize=10)
    ax.set_ylabel("Event Count")
    ax.set_title("KPI-04: Safety Events by Type (500 missions)", fontweight="bold", pad=12)
    plt.xticks(rotation=15, ha="right")
    save(fig, "chart_safety_events_by_type.png")

    # ── Chart 5: Mission Duration Trend (30-day rolling avg) ──
    _, rows = query(conn, """
        SELECT DATE(start_ts) AS day,
               ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END),1) AS avg_s,
               COUNT(*) AS n
        FROM fact_missions GROUP BY DATE(start_ts) ORDER BY day
    """)
    days   = [r[0] for r in rows]
    avg_s  = [r[1] if r[1] else None for r in rows]

    # Rolling 7-day average
    valid = [(d, v) for d, v in zip(days, avg_s) if v is not None]
    if len(valid) > 7:
        roll_days = [valid[i][0] for i in range(6, len(valid))]
        roll_avg  = [sum(valid[i-j][1] for j in range(7))/7 for i in range(6, len(valid))]
    else:
        roll_days, roll_avg = [], []

    fig, ax = plt.subplots(figsize=(11, 4))
    ax.scatter([v[0] for v in valid], [v[1] for v in valid],
               color=BRAND_COLORS[0], s=15, alpha=0.4, zorder=2, label="Daily avg")
    if roll_days:
        ax.plot(roll_days, roll_avg, color=BRAND_COLORS[0], linewidth=2.5, zorder=3, label="7-day rolling avg")
    ax.axhline(120, color="#dc2626", linestyle="--", linewidth=1.5, label="Target: 120s")
    ax.set_xlabel("Date")
    ax.set_ylabel("Avg Mission Duration (s)")
    ax.set_title("KPI-02: Mission Duration Trend", fontweight="bold", pad=12)
    ax.legend()
    # Show only every 30th x-tick to avoid clutter
    tick_step = max(1, len(days) // 8)
    ax.set_xticks(days[::tick_step])
    ax.set_xticklabels(days[::tick_step], rotation=30, ha="right", fontsize=8)
    save(fig, "chart_mission_duration_trend.png")

    conn.close()
    print("\nAll charts saved to outputs/")


if __name__ == "__main__":
    main()
