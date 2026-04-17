-- WallE3 Mission Analytics – Schema DDL
-- Compatible with SQLite and PostgreSQL (minor syntax differences noted)

-- ─────────────────────────────────────────────
-- DIMENSION TABLES
-- ─────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS dim_robot (
    robot_id        TEXT PRIMARY KEY,
    robot_name      TEXT NOT NULL,
    hardware_ver    TEXT,
    vlm_model       TEXT,
    gpu_model       TEXT,
    ros_distro      TEXT,
    commissioned_at TEXT,
    status          TEXT DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS dim_site (
    site_id         TEXT PRIMARY KEY,
    site_name       TEXT NOT NULL,
    site_type       TEXT,
    floor_area_m2   REAL,
    cell_width_m    REAL,
    cell_height_m   REAL,
    lighting_lux    INTEGER,
    location        TEXT
);

-- ─────────────────────────────────────────────
-- FACT TABLES
-- ─────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS fact_missions (
    mission_id          TEXT PRIMARY KEY,
    robot_id            TEXT REFERENCES dim_robot(robot_id),
    site_id             TEXT REFERENCES dim_site(site_id),
    operator_id         TEXT,
    start_ts            TEXT NOT NULL,
    end_ts              TEXT,
    duration_s          REAL,
    outcome             TEXT CHECK (outcome IN ('COMPLETED','FAILED','ABORTED','TIMEOUT')),
    failure_reason      TEXT,
    target_description  TEXT,
    target_type         TEXT,
    command_language    TEXT CHECK (command_language IN ('vi','en')),
    retry_count         INTEGER DEFAULT 0,
    total_states        INTEGER,
    inference_count     INTEGER,
    safety_event_count  INTEGER DEFAULT 0,
    shift               TEXT CHECK (shift IN ('morning','afternoon','night'))
);

CREATE TABLE IF NOT EXISTS fact_mission_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    site_id         TEXT,
    timestamp       TEXT NOT NULL,
    category        TEXT,
    event_type      TEXT,
    severity        TEXT,
    duration_s      REAL,
    payload_json    TEXT
);

CREATE TABLE IF NOT EXISTS fact_safety_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    site_id         TEXT,
    timestamp       TEXT NOT NULL,
    event_type      TEXT,
    severity        TEXT,
    distance_m      REAL,
    source          TEXT,
    duration_s      REAL,
    resolved        INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS fact_inference_events (
    event_id        TEXT PRIMARY KEY,
    mission_id      TEXT REFERENCES fact_missions(mission_id),
    robot_id        TEXT,
    timestamp       TEXT NOT NULL,
    duration_ms     REAL NOT NULL,
    target_found    INTEGER,
    confidence      REAL,
    retry_number    INTEGER DEFAULT 0,
    gpu_temp_c      REAL,
    gpu_memory_mb   REAL,
    outcome         TEXT
);

-- ─────────────────────────────────────────────
-- INDEXES
-- ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_missions_site    ON fact_missions(site_id);
CREATE INDEX IF NOT EXISTS idx_missions_robot   ON fact_missions(robot_id);
CREATE INDEX IF NOT EXISTS idx_missions_outcome ON fact_missions(outcome);
CREATE INDEX IF NOT EXISTS idx_missions_date    ON fact_missions(start_ts);
CREATE INDEX IF NOT EXISTS idx_events_mission   ON fact_mission_events(mission_id);
CREATE INDEX IF NOT EXISTS idx_safety_mission   ON fact_safety_events(mission_id);
CREATE INDEX IF NOT EXISTS idx_inference_mission ON fact_inference_events(mission_id);
