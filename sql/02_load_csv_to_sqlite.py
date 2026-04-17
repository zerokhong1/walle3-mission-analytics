#!/usr/bin/env python3
"""
02_load_csv_to_sqlite.py
Loads CSV files from data/ into the SQLite database at db/walle3_mission_analytics.sqlite
Runs schema creation and view creation as well.
Usage: python sql/02_load_csv_to_sqlite.py
"""

import sqlite3
import csv
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, "db", "walle3_mission_analytics.sqlite")
DATA_DIR = os.path.join(BASE_DIR, "data")
SQL_DIR  = os.path.join(BASE_DIR, "sql")

os.makedirs(os.path.join(BASE_DIR, "db"), exist_ok=True)


def run_sql_file(conn, filename):
    path = os.path.join(SQL_DIR, filename)
    with open(path, "r") as f:
        sql = f.read()
    # Strip .headers / .mode / .width directives (SQLite CLI only)
    lines = [l for l in sql.splitlines() if not l.strip().startswith(".")]
    clean_sql = "\n".join(lines)
    try:
        conn.executescript(clean_sql)
    except Exception as e:
        print(f"  WARN executescript: {e}")
    conn.commit()
    print(f"  Executed: {filename}")


def load_csv(conn, table, csv_file):
    path = os.path.join(DATA_DIR, csv_file)
    if not os.path.exists(path):
        print(f"  SKIP (not found): {path}")
        return 0
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        return 0
    cols = list(rows[0].keys())
    placeholders = ", ".join(["?"] * len(cols))
    col_names    = ", ".join(cols)
    sql = f"INSERT OR REPLACE INTO {table} ({col_names}) VALUES ({placeholders})"
    data = [[r[c] if r[c] != "" else None for c in cols] for r in rows]
    conn.executemany(sql, data)
    conn.commit()
    print(f"  Loaded: {table}  ({len(rows)} rows)")
    return len(rows)


def main():
    print(f"Building database: {DB_PATH}")

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("  Removed existing database.")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")

    print("\n1. Creating schema...")
    run_sql_file(conn, "01_create_schema.sql")

    print("\n2. Loading dimension tables...")
    load_csv(conn, "dim_robot", "dim_robot.csv")
    load_csv(conn, "dim_site",  "dim_site.csv")

    print("\n3. Loading fact tables...")
    load_csv(conn, "fact_missions",         "fact_missions.csv")
    load_csv(conn, "fact_mission_events",   "fact_mission_events.csv")
    load_csv(conn, "fact_safety_events",    "fact_safety_events.csv")
    load_csv(conn, "fact_inference_events", "fact_inference_events.csv")

    print("\n4. Creating views...")
    run_sql_file(conn, "03_views.sql")

    print("\n5. Verification...")
    tables = ["dim_robot","dim_site","fact_missions","fact_mission_events",
              "fact_safety_events","fact_inference_events"]
    for t in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {count} rows")

    views = conn.execute("SELECT name FROM sqlite_master WHERE type='view'").fetchall()
    print(f"\n  Views created: {[v[0] for v in views]}")

    conn.close()
    size_kb = os.path.getsize(DB_PATH) / 1024
    print(f"\nDone. Database size: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
