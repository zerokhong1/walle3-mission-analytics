# 05. Dashboard Specification

**Tool đề xuất:** Metabase (self-hosted) hoặc Apache Superset  
**Database:** SQLite (pilot) → PostgreSQL (production)  
**Refresh rate:** 5 phút (near-realtime)

---

## 1. Dashboard 1: Mission Operations Overview (Quản lý kho)

**Audience:** Warehouse Manager, Shift Supervisor  
**Refresh:** Every 5 minutes

### Layout (12-column grid)

```
┌─────────────────────────────────────────────────────────────────────┐
│  WALLE3 Mission Operations Dashboard   [Site: ▼]  [Shift: ▼]  [🔄] │
├──────────┬──────────┬──────────┬──────────┬──────────┬─────────────┤
│ Today's  │ Success  │ Avg Task │ Active   │ Safety   │ System      │
│ Missions │ Rate     │ Duration │ Robot    │ Events   │ Uptime      │
│   [143]  │  [82.5%] │  [94s]   │  [1/1]   │   [3]    │  [96.2%]   │
│          │ ▲ vs yest│ ▼ target │          │ ▲ vs yest│             │
├──────────┴──────────┴──────────┴──────────┴──────────┴─────────────┤
│                                                                      │
│  Success Rate Trend (30 days) – Line Chart            [cols 1-8]    │
│  ──────────────────────────────────────────                         │
│   100% ┤                            ___                             │
│    80% ┤──────────_____─────────────   ──────                       │
│    60% ┤                                                            │
│        └─────────────────────────────────────────────────────────  │
│              Apr 1    Apr 7    Apr 14   Apr 17                      │
│                                                                      │
│  Success Rate by Site (Bar)               [cols 9-12]               │
│  ─────────────────────────────                                      │
│  Warehouse A ████████ 85%                                           │
│  Staging B   ██████   79%                                           │
│  Lab C       ████████████ 92%                                       │
│                                                                      │
├──────────────────────────────────────────────────────────────────── │
│                                                                      │
│  Mission Outcome Distribution (Pie/Donut)     [cols 1-4]            │
│   COMPLETED 82.5%  FAILED 12%  TIMEOUT 4%  ABORTED 1.5%            │
│                                                                      │
│  Failure Mode Pareto (Bar + Line)             [cols 5-12]           │
│  VLM_NO_RECOGNITION  ████████████ 38%  ──────────── 38%            │
│  STUCK_UNRECOVERED   ████████     25%  ──────────── 63%            │
│  TIMEOUT             ██████       19%  ──────────── 82%            │
│  OPERATOR_CANCEL     ████         13%  ──────────── 95%            │
│  SAFETY_ABORT        █              5%  ──────────── 100%           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

**Filters:** Date range, Site, Robot, Shift, Target Type

---

## 2. Dashboard 2: VLM Performance (Kỹ sư AI)

**Audience:** AI Engineer, Systems Engineer  
**Refresh:** Every 15 minutes

### Charts

| # | Chart | Type | X-axis | Y-axis | Notes |
|---|-------|------|--------|--------|-------|
| 1 | VLM Latency Distribution | Histogram | latency bucket (0-2s, 2-4s, ...) | count | Show P50, P95 lines |
| 2 | Latency by Hour of Day | Line | hour (0-23) | avg_ms, p95_ms | Identify peak hours |
| 3 | Recognition Rate by Target Type | Horizontal bar | target_type | VRR % | Color: green/yellow/red |
| 4 | Confidence Score Distribution | Box plot | target_type | confidence 0-1 | Per object class |
| 5 | Inference Outcome Breakdown | Stacked bar | date | SUCCESS / NO_MATCH / TIMEOUT / OOM | Daily |
| 6 | GPU Temperature vs Latency | Scatter | gpu_temp_c | duration_ms | Correlation check |

**Key metric cards:**
- P50 Latency: `5,234 ms`
- P95 Latency: `7,891 ms`
- Recognition Rate: `81.3%`
- Timeout Rate: `2.1%`

---

## 3. Dashboard 3: Safety Monitor (An toàn lao động)

**Audience:** Safety Officer, Shift Lead  
**Refresh:** Real-time (1 minute)

### Charts

| # | Chart | Type | Notes |
|---|-------|------|-------|
| 1 | Safety Event Timeline | Event timeline | Color-coded by severity |
| 2 | Safety Events by Type (30d) | Bar | OBSTACLE_DETECTED, SAFETY_STOP, NEAR_MISS, E-STOP |
| 3 | Safety Events by Site | Heatmap | Site × Week |
| 4 | Time Since Last Safety Event | KPI card | Minutes; red if < 30 min |
| 5 | Near-Miss Distance Distribution | Histogram | min_distance_m |

**Alert panel:**
- EMERGENCY_STOP in last 24h: `0` (green) / `1+` (red flashing)
- CFMR this shift: `100%` / `<100%` (yellow warning)

---

## 4. Dashboard 4: Operational Trends (Weekly Review)

**Audience:** PM, Operations Lead  
**Refresh:** Daily

### Charts

| # | Chart | Notes |
|---|-------|-------|
| 1 | Week-over-week mission volume | Bar grouped by outcome |
| 2 | Success rate trend 12 weeks | Line with rolling 4-week avg |
| 3 | Avg duration trend | Line; target line at 120s |
| 4 | Top 5 failure modes this week vs last week | Grouped bar |
| 5 | Task volume by target type | Stacked area |
| 6 | Operator command language split | Donut (vi/en) |

---

## 5. Recommended Tool Stack

```
Data source: SQLite (pilot) → PostgreSQL (production)
Dashboard:   Metabase Community Edition (free, self-hosted)
Alternative: Apache Superset, Grafana + SQLite plugin
Export:      PDF snapshot, Slack webhook for daily digest
```

**Metabase setup:**
1. Add SQLite datasource → point to `db/walle3_mission_analytics.sqlite`
2. Use "Native Query" mode for custom SQL views
3. Build questions from `v_mission_summary`, `v_kpi_*` views
4. Pin questions to Dashboard 1–4
