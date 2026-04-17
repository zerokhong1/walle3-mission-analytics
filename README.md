# walle3-mission-analytics

Mission telemetry, KPI, SQL, and dashboard package for **WallE3-VLM**.

This repository turns [`walle3-vlm`](https://github.com/zerokhong1/walle3-vlm) from a robotics demo into a **deployment analytics project**: it defines a normalized event contract, generates synthetic mission telemetry, provides SQL models and views, and packages the outputs as a dashboard-ready portfolio artifact for roles such as Robotics Business Analyst Engineer, Deployment Analyst, Solutions Analyst, or Data/Operations Analyst in robotics.

## Why this exists

`walle3-vlm` already demonstrates:
- ROS 2 Jazzy + Gazebo Harmonic
- Local Qwen2.5-VL planning
- A fast safety loop plus a slower VLM inference loop
- LiDAR safety, camera low-obstacle handling, and anti-stuck recovery

What is still missing for an analytics/deployment application is the layer below:
- Mission definition and boundaries
- Event taxonomy
- KPI dictionary
- SQL-friendly fact tables
- Dashboard specifications
- Intervention and safety analysis
- A logging strategy that can later be connected to real ROS topics

## Key design insight

The current codebase publishes `/behavior_state` from **both** `vlm_planner.py` and `wander.py`.  
For analytics, that is not enough: the same topic mixes **planner state** (`PLANNING`, `SEARCHING`, `COMPLETED`) and **controller mode** (`VLM_TASK`, `CAM_AVOID`, `ATTENTION`, `CURIOUS`).

This package fixes that at the analytics level by:
1. Keeping a raw event log
2. Proposing normalized topics `/planner/state` and `/controller/mode`
3. Defining an event contract that separates mission lifecycle, planner state, controller mode, inference events, safety events, and operator events

## Repository structure

```
walle3-mission-analytics/
├── README.md
├── docs/
│   ├── 01_Project_Framing_vi.md          ← business + analytics framing
│   ├── 02_Telemetry_Event_Taxonomy_vi.md ← event contract and schema
│   ├── 03_KPI_Dictionary_vi.md           ← KPI definitions and formulas
│   ├── 04_SQL_Data_Model_vi.md           ← SQL model, tables, views, queries
│   ├── 05_Dashboard_Spec_vi.md           ← dashboard wireframe and visual design
│   ├── 06_Synthetic_Findings_vi.md       ← findings based on generated data
│   ├── 07_Logger_Integration_Guide_vi.md ← how to instrument walle3-vlm
│   ├── 08_CV_Interview_Usage_vi.md       ← how to present this project
│   └── 09_Sources_and_Notes.md           ← source links and assumptions
├── data/
│   ├── dim_robot.csv                     ← robot dimension table
│   ├── dim_site.csv                      ← site/zone dimension table
│   ├── fact_missions.csv                 ← mission-level fact table (500 missions)
│   ├── fact_mission_events.csv           ← event-level telemetry (~8000 rows)
│   ├── fact_safety_events.csv            ← safety events log
│   └── fact_inference_events.csv         ← VLM inference performance log
├── sql/
│   ├── 01_create_schema.sql              ← DDL for all tables
│   ├── 02_load_csv_to_sqlite.py          ← load CSVs into SQLite
│   ├── 03_views.sql                      ← analytical views
│   └── 04_sample_queries.sql             ← KPI and analysis queries
├── db/
│   └── walle3_mission_analytics.sqlite   ← prebuilt SQLite database
├── analysis/
│   ├── generate_synthetic_data.py        ← regenerate all CSV data
│   └── build_charts.py                   ← generate chart PNG outputs
├── integration/
│   └── mission_logger_node.py            ← ROS 2 logger stub (future live data)
├── model/
│   └── WALLE3_Mission_Analytics_Workbook_README.md ← executive workbook structure
└── outputs/
    ├── chart_success_rate_by_site.png
    ├── chart_failure_pareto.png
    ├── chart_vlm_latency_distribution.png
    ├── chart_safety_events_by_type.png
    └── chart_mission_duration_trend.png
```

## Fastest way to demo this project

1. Open `docs/06_Synthetic_Findings_vi.md`.
2. Show `outputs/chart_success_rate_by_site.png` and `outputs/chart_failure_pareto.png`.
3. Open `model/WALLE3_Mission_Analytics_Workbook_README.md` for an executive KPI snapshot.
4. Mention the instrumentation insight: raw `/behavior_state` is overloaded, so you introduced normalized analytics topics.

## Rebuild instructions

```bash
# Regenerate synthetic data
python analysis/generate_synthetic_data.py

# Rebuild SQLite database
python sql/02_load_csv_to_sqlite.py

# Rebuild charts
python analysis/build_charts.py
```

**Requirements:** `pip install pandas matplotlib numpy sqlite3`

## Best interview line

> I did not stop at building a VLM robot demo. I added a mission telemetry model, KPI definitions, SQL views, a dashboard spec, and a logger integration path so the prototype can be evaluated like a real deployment system.
