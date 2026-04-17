-- WallE3 Mission Analytics – Sample Analysis Queries
-- Run: sqlite3 db/walle3_mission_analytics.sqlite ".read sql/04_sample_queries.sql"

.headers on
.mode column
.width 20 10 10 10 10 10

-- ══════════════════════════════════════════════
-- Q1: Overall KPI Summary
-- ══════════════════════════════════════════════
SELECT '=== OVERALL KPI SUMMARY ===' AS query_name;
SELECT
    COUNT(*)   AS total_missions,
    ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS success_rate_pct,
    ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END),1) AS avg_duration_s,
    SUM(safety_event_count) AS total_safety_events,
    ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN retry_count ELSE NULL END),2) AS avg_retries_on_success
FROM fact_missions;

-- ══════════════════════════════════════════════
-- Q2: Success Rate by Site
-- ══════════════════════════════════════════════
SELECT '=== SUCCESS RATE BY SITE ===' AS query_name;
SELECT site_id, SUM(total_missions) AS missions,
       ROUND(SUM(completed)*100.0/SUM(total_missions),1) AS success_pct
FROM v_kpi_mission_success_rate
GROUP BY site_id ORDER BY success_pct DESC;

-- ══════════════════════════════════════════════
-- Q3: Failure Mode Pareto
-- ══════════════════════════════════════════════
SELECT '=== FAILURE MODE PARETO ===' AS query_name;
SELECT failure_reason, failure_count, pct_of_failures,
       ROUND(SUM(pct_of_failures) OVER (ORDER BY failure_count DESC), 1) AS cumulative_pct
FROM v_kpi_failure_modes;

-- ══════════════════════════════════════════════
-- Q4: VLM Latency by Hour of Day
-- ══════════════════════════════════════════════
SELECT '=== VLM LATENCY BY HOUR ===' AS query_name;
SELECT hour_of_day, avg_ms, p95_approx_ms, recognition_rate_pct, inference_count
FROM v_kpi_vlm_latency
ORDER BY hour_of_day;

-- ══════════════════════════════════════════════
-- Q5: Safety Events by Type and Site
-- ══════════════════════════════════════════════
SELECT '=== SAFETY EVENTS BY TYPE ===' AS query_name;
SELECT event_type, severity, SUM(event_count) AS total, ROUND(AVG(rate_per_100),2) AS avg_rate_per_100
FROM v_kpi_safety_event_rate
GROUP BY event_type, severity ORDER BY total DESC;

-- ══════════════════════════════════════════════
-- Q6: Success Rate by Target Type
-- ══════════════════════════════════════════════
SELECT '=== SUCCESS RATE BY TARGET TYPE ===' AS query_name;
SELECT
    target_type,
    COUNT(*) AS total,
    ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS success_pct,
    ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END),1) AS avg_duration_s
FROM fact_missions
GROUP BY target_type ORDER BY success_pct DESC;

-- ══════════════════════════════════════════════
-- Q7: Daily Success Rate Trend (last 14 days)
-- ══════════════════════════════════════════════
SELECT '=== DAILY TREND (LAST 14 DAYS) ===' AS query_name;
SELECT day, total_missions, success_rate_pct, avg_duration_s, total_safety_events
FROM v_daily_kpi_snapshot
ORDER BY day DESC LIMIT 14;

-- ══════════════════════════════════════════════
-- Q8: Shift Performance Comparison
-- ══════════════════════════════════════════════
SELECT '=== SHIFT PERFORMANCE ===' AS query_name;
SELECT shift,
       COUNT(*) AS missions,
       ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS success_pct,
       ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END),1) AS avg_s,
       SUM(safety_event_count) AS safety_events
FROM fact_missions
GROUP BY shift ORDER BY success_pct DESC;

-- ══════════════════════════════════════════════
-- Q9: First Attempt Success Rate by Target Type
-- ══════════════════════════════════════════════
SELECT '=== FIRST ATTEMPT SUCCESS RATE ===' AS query_name;
SELECT target_type, SUM(completed_missions) AS total,
       SUM(first_attempt_success) AS first_attempt,
       ROUND(SUM(first_attempt_success)*100.0/SUM(completed_missions),1) AS fasr_pct
FROM v_kpi_first_attempt
GROUP BY target_type ORDER BY fasr_pct DESC;

-- ══════════════════════════════════════════════
-- Q10: Command Language Split
-- ══════════════════════════════════════════════
SELECT '=== COMMAND LANGUAGE SPLIT ===' AS query_name;
SELECT command_language,
       COUNT(*) AS missions,
       ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM fact_missions),1) AS pct
FROM fact_missions
GROUP BY command_language;
