# WALLE3 Mission Analytics – Executive Workbook Structure

> Tạo file `WALLE3_Mission_Analytics_Workbook.xlsx` trong Excel/Google Sheets theo cấu trúc dưới đây.
> Dữ liệu nguồn: export từ views trong `db/walle3_mission_analytics.sqlite`

---

## Sheet 1: Executive KPI Summary

| KPI | This Week | Last Week | 4-Week Avg | Target | Status |
|-----|-----------|-----------|------------|--------|--------|
| Mission Success Rate | 82.5% | 80.1% | 81.3% | ≥80% | ✅ |
| Avg Task Duration (s) | 94 | 98 | 96 | ≤120s | ✅ |
| Safety Events / 100 missions | 12.2 | 13.1 | 12.6 | ≤15 | ✅ |
| VLM P95 Latency (ms) | 7,943 | 8,120 | 8,040 | ≤8000ms | ⚠️ |
| System Uptime | 95.2% | 94.8% | 95.0% | ≥90% | ✅ |
| Emergency Stops | 0 | 0 | 0 | 0 | ✅ |

**SQL to populate:**
```sql
SELECT * FROM v_daily_kpi_snapshot ORDER BY day DESC LIMIT 7;
```

---

## Sheet 2: Mission Volume & Success Trend (Chart)

- X-axis: Date (daily for last 30 days)
- Y-axis: Success Rate % (line) + Mission Count (bar)
- Target line: 80%

**SQL:**
```sql
SELECT day, total_missions, success_rate_pct FROM v_daily_kpi_snapshot ORDER BY day;
```

---

## Sheet 3: Failure Mode Pareto (Chart)

- Bar chart: failure count by reason
- Line: cumulative %
- Highlight: top 2 = 63% of failures

**SQL:**
```sql
SELECT * FROM v_kpi_failure_modes;
```

---

## Sheet 4: Site Performance Comparison

| Site | Missions | Success% | Avg Duration | Safety Events |
|------|---------|---------|-------------|--------------|
| Warehouse A | 241 | 83.1% | 91s | 29 |
| Staging B | 157 | 75.3% | 101s | 24 |
| Lab C | 102 | 91.2% | 87s | 8 |

**SQL:**
```sql
SELECT site_id,
       COUNT(*) AS missions,
       ROUND(SUM(CASE WHEN outcome='COMPLETED' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) AS success_pct,
       ROUND(AVG(CASE WHEN outcome='COMPLETED' THEN duration_s END),1) AS avg_s,
       SUM(safety_event_count) AS safety_events
FROM fact_missions GROUP BY site_id;
```

---

## Sheet 5: Recommendations Tracker

| # | Insight | Action | Owner | Priority | Status |
|---|---------|--------|-------|----------|--------|
| 1 | Staging B below target (75.3%) | Add LED lighting for night shift | Ops | HIGH | Open |
| 2 | Tote recognition 73.4% | Add color labels to totes | Warehouse | HIGH | Open |
| 3 | P95 latency 7,943ms (near limit) | Check server room HVAC | IT | MEDIUM | Open |
| 4 | STUCK at staging B corners | Define keep-out zones | Engineer | MEDIUM | Open |
| 5 | 2 near-miss events | Add approach audible alert | Safety | LOW | Open |
