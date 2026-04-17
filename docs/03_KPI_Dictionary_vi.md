# 03. Từ điển KPI (KPI Dictionary)

---

## 1. KPI Tier 1 – Mission Performance

### KPI-01: Mission Success Rate (MSR)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Tỷ lệ mission kết thúc với outcome = COMPLETED |
| **Công thức** | `COUNT(outcome='COMPLETED') / COUNT(*) × 100` |
| **Đơn vị** | % |
| **Target** | ≥ 80% |
| **Cắt nhỏ (Slice by)** | site_id, robot_id, shift, target_type, operator_id |
| **SQL View** | `v_kpi_mission_success_rate` |
| **Cảnh báo** | < 70% trong 1 ca → alert |

### KPI-02: Average Mission Duration (AMD)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Thời gian trung bình từ MISSION_START đến MISSION_END |
| **Công thức** | `AVG(end_ts - start_ts)` chỉ tính mission COMPLETED |
| **Đơn vị** | giây |
| **Target** | ≤ 120 giây |
| **Slice by** | site_id, robot_id, target_type |
| **SQL View** | `v_kpi_mission_duration` |
| **Cảnh báo** | > 150s P75 → investigate |

### KPI-03: First-Attempt Success Rate (FASR)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Tỷ lệ mission hoàn thành mà không cần retry lần nào |
| **Công thức** | `COUNT(retry_count=0 AND outcome='COMPLETED') / COUNT(outcome='COMPLETED') × 100` |
| **Đơn vị** | % |
| **Target** | ≥ 65% |
| **Slice by** | target_type, site_id |
| **SQL View** | `v_kpi_first_attempt` |

---

## 2. KPI Tier 1 – Safety

### KPI-04: Safety Event Rate (SER)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Số safety event trên 100 mission |
| **Công thức** | `COUNT(safety_events) / COUNT(missions) × 100` |
| **Đơn vị** | events per 100 missions |
| **Target** | EMERGENCY_STOP = 0; tổng safety events ≤ 15/100 |
| **Slice by** | event_type, site_id, shift |
| **SQL View** | `v_kpi_safety_event_rate` |
| **Cảnh báo** | Bất kỳ EMERGENCY_STOP nào → immediate alert |

### KPI-05: Collision-Free Mission Rate (CFMR)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Tỷ lệ mission không có sự kiện NEAR_MISS hoặc EMERGENCY_STOP |
| **Công thức** | `1 - COUNT(mission_id có ≥1 near_miss/e_stop) / COUNT(missions)` |
| **Đơn vị** | % |
| **Target** | 100% |
| **SQL View** | `v_kpi_collision_free` |

---

## 3. KPI Tier 2 – VLM Performance

### KPI-06: VLM Inference Latency (P50 / P95)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Thời gian từ INFERENCE_START đến INFERENCE_END |
| **Công thức** | `PERCENTILE_CONT(0.50) / PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY duration_ms)` |
| **Đơn vị** | milliseconds |
| **Target** | P50 ≤ 5000 ms; P95 ≤ 8000 ms |
| **Slice by** | robot_id, hour_of_day |
| **SQL View** | `v_kpi_vlm_latency` |

### KPI-07: VLM Recognition Rate (VRR)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Tỷ lệ lần inference mà VLM xác định được mục tiêu (target_found=TRUE) |
| **Công thức** | `COUNT(target_found=TRUE) / COUNT(*) × 100` |
| **Đơn vị** | % |
| **Target** | ≥ 80% |
| **Slice by** | target_type, lighting_condition |
| **SQL View** | `v_kpi_vlm_recognition` |

---

## 4. KPI Tier 2 – Operational

### KPI-08: System Uptime per Shift

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | % thời gian ca mà robot ở trạng thái sẵn sàng nhận lệnh |
| **Công thức** | `(shift_duration - total_downtime) / shift_duration × 100` |
| **Đơn vị** | % |
| **Target** | ≥ 90% |
| **SQL View** | `v_kpi_uptime` |

### KPI-09: Failure Mode Distribution

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Phân bố nguyên nhân thất bại của mission FAILED |
| **Công thức** | `COUNT(*) GROUP BY failure_reason` |
| **Đơn vị** | count + % |
| **Failure categories** | `VLM_NO_RECOGNITION`, `STUCK_UNRECOVERED`, `TIMEOUT`, `OPERATOR_CANCEL`, `SAFETY_ABORT`, `HARDWARE_ERROR` |
| **SQL View** | `v_kpi_failure_modes` |

### KPI-10: Mean Time Between Safety Events (MTBSE)

| Trường | Nội dung |
|--------|----------|
| **Định nghĩa** | Thời gian trung bình giữa 2 safety event liên tiếp |
| **Công thức** | `total_operation_time / COUNT(safety_events)` |
| **Đơn vị** | phút |
| **Target** | ≥ 60 phút |
| **SQL View** | `v_kpi_mtbse` |

---

## 5. KPI Dashboard Summary Table

| KPI | Target | Alert Threshold | Update Freq |
|-----|--------|-----------------|-------------|
| KPI-01 MSR | ≥ 80% | < 70% | Per shift |
| KPI-02 AMD | ≤ 120s | > 150s P75 | Per shift |
| KPI-03 FASR | ≥ 65% | < 50% | Per day |
| KPI-04 SER | ≤ 15/100 | Any EMERGENCY_STOP | Real-time |
| KPI-05 CFMR | 100% | Any near-miss | Real-time |
| KPI-06 P95 Latency | ≤ 8000ms | > 12000ms | Per hour |
| KPI-07 VRR | ≥ 80% | < 65% | Per day |
| KPI-08 Uptime | ≥ 90% | < 85% | Per shift |
| KPI-09 Failure modes | Pareto insight | Top cause > 40% | Per week |
| KPI-10 MTBSE | ≥ 60 min | < 30 min | Per day |
