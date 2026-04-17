-- WallE3 Mission Analytics – Analytical Views

-- ─────────────────────────────────────────────
-- KPI VIEWS
-- ─────────────────────────────────────────────

DROP VIEW IF EXISTS v_kpi_mission_success_rate;
CREATE VIEW v_kpi_mission_success_rate AS
SELECT
    site_id,
    robot_id,
    shift,
    DATE(start_ts) AS mission_date,
    COUNT(*) AS total_missions,
    SUM(CASE WHEN outcome = 'COMPLETED' THEN 1 ELSE 0 END) AS completed,
    SUM(CASE WHEN outcome != 'COMPLETED' THEN 1 ELSE 0 END) AS not_completed,
    ROUND(SUM(CASE WHEN outcome = 'COMPLETED' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS success_rate_pct
FROM fact_missions
GROUP BY site_id, robot_id, shift, DATE(start_ts);

DROP VIEW IF EXISTS v_kpi_failure_modes;
CREATE VIEW v_kpi_failure_modes AS
SELECT
    failure_reason,
    COUNT(*) AS failure_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_missions WHERE outcome IN ('FAILED','TIMEOUT','ABORTED')), 1) AS pct_of_failures
FROM fact_missions
WHERE outcome IN ('FAILED', 'TIMEOUT', 'ABORTED')
  AND failure_reason IS NOT NULL
GROUP BY failure_reason
ORDER BY failure_count DESC;

DROP VIEW IF EXISTS v_kpi_mission_duration;
CREATE VIEW v_kpi_mission_duration AS
SELECT
    site_id,
    robot_id,
    shift,
    target_type,
    COUNT(*) AS mission_count,
    ROUND(AVG(duration_s), 1)  AS avg_duration_s,
    ROUND(MIN(duration_s), 1)  AS min_duration_s,
    ROUND(MAX(duration_s), 1)  AS max_duration_s
FROM fact_missions
WHERE outcome = 'COMPLETED' AND duration_s IS NOT NULL
GROUP BY site_id, robot_id, shift, target_type;

DROP VIEW IF EXISTS v_kpi_safety_event_rate;
CREATE VIEW v_kpi_safety_event_rate AS
SELECT
    s.site_id,
    s.event_type,
    s.severity,
    COUNT(*) AS event_count,
    COUNT(DISTINCT s.mission_id) AS missions_affected,
    ROUND(COUNT(*) * 100.0 / (
        SELECT COUNT(*) FROM fact_missions m WHERE m.site_id = s.site_id
    ), 2) AS rate_per_100
FROM fact_safety_events s
GROUP BY s.site_id, s.event_type, s.severity
ORDER BY event_count DESC;

DROP VIEW IF EXISTS v_kpi_vlm_latency;
CREATE VIEW v_kpi_vlm_latency AS
SELECT
    robot_id,
    CAST(STRFTIME('%H', timestamp) AS INTEGER) AS hour_of_day,
    COUNT(*) AS inference_count,
    ROUND(AVG(duration_ms), 0)       AS avg_ms,
    ROUND(MIN(duration_ms), 0)       AS min_ms,
    ROUND(MAX(duration_ms), 0)       AS max_ms,
    ROUND(AVG(duration_ms) * 1.35, 0) AS p95_approx_ms,
    ROUND(AVG(CASE WHEN target_found = 1 THEN 1.0 ELSE 0.0 END) * 100, 1) AS recognition_rate_pct
FROM fact_inference_events
WHERE outcome IN ('SUCCESS', 'NO_MATCH')
GROUP BY robot_id, CAST(STRFTIME('%H', timestamp) AS INTEGER);

DROP VIEW IF EXISTS v_kpi_first_attempt;
CREATE VIEW v_kpi_first_attempt AS
SELECT
    site_id,
    target_type,
    COUNT(*) AS completed_missions,
    SUM(CASE WHEN retry_count = 0 THEN 1 ELSE 0 END) AS first_attempt_success,
    ROUND(SUM(CASE WHEN retry_count = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS fasr_pct
FROM fact_missions
WHERE outcome = 'COMPLETED'
GROUP BY site_id, target_type;

DROP VIEW IF EXISTS v_kpi_collision_free;
CREATE VIEW v_kpi_collision_free AS
SELECT
    m.site_id,
    DATE(m.start_ts) AS mission_date,
    COUNT(*) AS total_missions,
    COUNT(DISTINCT s.mission_id) AS missions_with_near_miss_or_estop,
    ROUND((1.0 - COUNT(DISTINCT s.mission_id) * 1.0 / COUNT(*)) * 100, 1) AS cfmr_pct
FROM fact_missions m
LEFT JOIN fact_safety_events s
    ON m.mission_id = s.mission_id
    AND s.event_type IN ('NEAR_MISS', 'EMERGENCY_STOP')
GROUP BY m.site_id, DATE(m.start_ts);

-- ─────────────────────────────────────────────
-- CONVENIENCE VIEWS
-- ─────────────────────────────────────────────

DROP VIEW IF EXISTS v_mission_summary;
CREATE VIEW v_mission_summary AS
SELECT
    m.mission_id,
    m.robot_id,
    m.site_id,
    m.operator_id,
    m.start_ts,
    m.end_ts,
    m.duration_s,
    m.outcome,
    m.failure_reason,
    m.target_type,
    m.command_language,
    m.retry_count,
    m.safety_event_count,
    m.shift,
    COALESCE(i.avg_inference_ms, 0)  AS avg_inference_ms,
    COALESCE(i.inference_count, 0)   AS inference_count,
    DATE(m.start_ts)                  AS mission_date,
    STRFTIME('%W', m.start_ts)        AS week_of_year
FROM fact_missions m
LEFT JOIN (
    SELECT mission_id,
           COUNT(*) AS inference_count,
           ROUND(AVG(duration_ms), 0) AS avg_inference_ms
    FROM fact_inference_events
    GROUP BY mission_id
) i ON m.mission_id = i.mission_id;

DROP VIEW IF EXISTS v_daily_kpi_snapshot;
CREATE VIEW v_daily_kpi_snapshot AS
SELECT
    DATE(start_ts)  AS day,
    COUNT(*)        AS total_missions,
    ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS success_rate_pct,
    ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END), 1)  AS avg_duration_s,
    SUM(safety_event_count) AS total_safety_events,
    SUM(CASE WHEN outcome IN ('FAILED','TIMEOUT','ABORTED') THEN 1 ELSE 0 END) AS total_failures
FROM fact_missions
GROUP BY DATE(start_ts)
ORDER BY day;
