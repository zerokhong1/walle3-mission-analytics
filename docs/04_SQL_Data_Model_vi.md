# 04. SQL Data Model

---

## 1. Entity Relationship Diagram

```
dim_robot ──┐
            ├──< fact_missions >──┬── fact_mission_events
dim_site  ──┘                    ├── fact_safety_events
                                  └── fact_inference_events
```

---

## 2. Dimension Tables

### dim_robot

```sql
CREATE TABLE dim_robot (
    robot_id        TEXT PRIMARY KEY,   -- 'robot_01', 'robot_02'
    robot_name      TEXT NOT NULL,
    hardware_ver    TEXT,               -- 'v1.0', 'v1.1'
    vlm_model       TEXT,               -- 'Qwen2.5-VL-3B-Instruct'
    gpu_model       TEXT,               -- 'RTX 3060 12GB'
    ros_distro      TEXT,               -- 'jazzy'
    commissioned_at DATE,
    status          TEXT DEFAULT 'active'
);
```

### dim_site

```sql
CREATE TABLE dim_site (
    site_id         TEXT PRIMARY KEY,   -- 'site_warehouse_a'
    site_name       TEXT NOT NULL,
    site_type       TEXT,               -- 'warehouse', 'staging', 'lab'
    floor_area_m2   REAL,
    cell_width_m    REAL,
    cell_height_m   REAL,
    lighting_lux    INTEGER,
    location        TEXT
);
```

---

## 3. Fact Tables

### fact_missions (grain: 1 row per mission)

```sql
CREATE TABLE fact_missions (
    mission_id          TEXT PRIMARY KEY,
    robot_id            TEXT REFERENCES dim_robot(robot_id),
    site_id             TEXT REFERENCES dim_site(site_id),
    operator_id         TEXT,
    start_ts            TEXT NOT NULL,          -- ISO-8601
    end_ts              TEXT,
    duration_s          REAL,
    outcome             TEXT CHECK (outcome IN
                            ('COMPLETED','FAILED','ABORTED','TIMEOUT')),
    failure_reason      TEXT,                   -- NULL if COMPLETED
    target_description  TEXT,
    target_type         TEXT,                   -- 'box','tote','pallet','barrel'
    command_language    TEXT CHECK (command_language IN ('vi','en')),
    retry_count         INTEGER DEFAULT 0,
    total_states        INTEGER,
    inference_count     INTEGER,
    safety_event_count  INTEGER DEFAULT 0,
    shift               TEXT CHECK (shift IN ('morning','afternoon','night'))
);
```

### fact_mission_events (grain: 1 row per state/mode transition)

```sql
CREATE TABLE fact_mission_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    site_id         TEXT,
    timestamp       TEXT NOT NULL,
    category        TEXT,   -- PLANNER_STATE, CONTROLLER_MODE, OPERATOR_EVENT
    event_type      TEXT,
    severity        TEXT,
    duration_s      REAL,   -- time spent in this state/mode
    payload_json    TEXT    -- JSON blob for extra fields
);
```

### fact_safety_events (grain: 1 row per safety event)

```sql
CREATE TABLE fact_safety_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    site_id         TEXT,
    timestamp       TEXT NOT NULL,
    event_type      TEXT,   -- OBSTACLE_DETECTED, SAFETY_STOP, NEAR_MISS, EMERGENCY_STOP, STUCK_DETECTED
    severity        TEXT,
    distance_m      REAL,
    source          TEXT,   -- 'lidar', 'camera', 'hardware'
    duration_s      REAL,
    resolved        INTEGER DEFAULT 1  -- 1=resolved, 0=ongoing
);
```

### fact_inference_events (grain: 1 row per VLM inference call)

```sql
CREATE TABLE fact_inference_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    timestamp       TEXT NOT NULL,
    duration_ms     REAL NOT NULL,
    target_found    INTEGER,    -- 1=found, 0=not found
    confidence      REAL,       -- 0.0–1.0
    retry_number    INTEGER DEFAULT 0,
    gpu_temp_c      REAL,
    gpu_memory_mb   REAL,
    outcome         TEXT        -- 'SUCCESS','NO_MATCH','TIMEOUT','OOM'
);
```

---

## 4. Analytical Views

### v_kpi_mission_success_rate
```sql
CREATE VIEW v_kpi_mission_success_rate AS
SELECT
    site_id,
    robot_id,
    shift,
    DATE(start_ts) AS mission_date,
    COUNT(*) AS total_missions,
    SUM(CASE WHEN outcome = 'COMPLETED' THEN 1 ELSE 0 END) AS completed,
    ROUND(SUM(CASE WHEN outcome = 'COMPLETED' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS success_rate_pct
FROM fact_missions
GROUP BY site_id, robot_id, shift, DATE(start_ts);
```

### v_kpi_failure_modes
```sql
CREATE VIEW v_kpi_failure_modes AS
SELECT
    failure_reason,
    COUNT(*) AS failure_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_failures
FROM fact_missions
WHERE outcome IN ('FAILED', 'TIMEOUT', 'ABORTED')
GROUP BY failure_reason
ORDER BY failure_count DESC;
```

### v_kpi_vlm_latency
```sql
CREATE VIEW v_kpi_vlm_latency AS
SELECT
    robot_id,
    STRFTIME('%H', timestamp) AS hour_of_day,
    COUNT(*) AS inference_count,
    ROUND(AVG(duration_ms), 0)  AS avg_ms,
    ROUND(MIN(duration_ms), 0)  AS min_ms,
    ROUND(MAX(duration_ms), 0)  AS max_ms,
    -- SQLite percentile approximation
    ROUND(AVG(duration_ms) * 1.3, 0) AS p95_approx_ms
FROM fact_inference_events
WHERE outcome = 'SUCCESS'
GROUP BY robot_id, STRFTIME('%H', timestamp);
```

### v_kpi_safety_event_rate
```sql
CREATE VIEW v_kpi_safety_event_rate AS
SELECT
    s.site_id,
    s.event_type,
    COUNT(*) AS event_count,
    COUNT(DISTINCT s.mission_id) AS missions_affected,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_missions m WHERE m.site_id = s.site_id), 2) AS rate_per_100
FROM fact_safety_events s
GROUP BY s.site_id, s.event_type
ORDER BY event_count DESC;
```

### v_mission_summary (convenience view for dashboard)
```sql
CREATE VIEW v_mission_summary AS
SELECT
    m.mission_id,
    m.robot_id,
    m.site_id,
    m.start_ts,
    m.duration_s,
    m.outcome,
    m.failure_reason,
    m.target_type,
    m.command_language,
    m.retry_count,
    m.safety_event_count,
    m.shift,
    COALESCE(i.avg_inference_ms, 0) AS avg_inference_ms,
    COALESCE(i.inference_count, 0) AS inference_count
FROM fact_missions m
LEFT JOIN (
    SELECT mission_id,
           COUNT(*) AS inference_count,
           ROUND(AVG(duration_ms), 0) AS avg_inference_ms
    FROM fact_inference_events
    GROUP BY mission_id
) i ON m.mission_id = i.mission_id;
```

---

## 5. Sample Analysis Queries

```sql
-- Q1: Daily success rate trend
SELECT DATE(start_ts) AS day, success_rate_pct
FROM v_kpi_mission_success_rate
GROUP BY day ORDER BY day;

-- Q2: Failure Pareto
SELECT failure_reason, failure_count, pct_of_failures
FROM v_kpi_failure_modes LIMIT 10;

-- Q3: VLM latency by hour of day
SELECT hour_of_day, avg_ms, p95_approx_ms
FROM v_kpi_vlm_latency ORDER BY hour_of_day;

-- Q4: Sites with most safety events
SELECT site_id, SUM(event_count) AS total_events
FROM v_kpi_safety_event_rate GROUP BY site_id ORDER BY total_events DESC;

-- Q5: Success rate by target type
SELECT target_type,
       COUNT(*) AS total,
       ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS pct
FROM fact_missions GROUP BY target_type ORDER BY pct DESC;

-- Q6: Mission duration P50/P75/P95 by shift
SELECT shift,
       COUNT(*) AS n,
       ROUND(AVG(duration_s),1) AS avg_s,
       ROUND(MAX(duration_s),1) AS max_s
FROM fact_missions WHERE outcome='COMPLETED'
GROUP BY shift ORDER BY shift;
```
