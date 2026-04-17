# 06. Phát hiện từ dữ liệu tổng hợp (Synthetic Findings)

> **Lưu ý:** Tất cả số liệu dưới đây được rút ra từ **500 synthetic missions** được generate bởi `analysis/generate_synthetic_data.py`. Dữ liệu mô phỏng hành vi thực tế của WallE3-VLM dựa trên benchmarks đã biết.

---

## 1. Tổng quan Dataset

| Metric | Giá trị |
|--------|---------|
| Tổng missions | 500 |
| Thời gian bao phủ | 250 ngày (2 ca/ngày) |
| Robots | robot_01, robot_02 |
| Sites | site_warehouse_a, site_staging_b, site_lab_c |
| Tổng events | ~8,200 |
| Tổng safety events | ~61 |
| Tổng inference calls | ~1,050 |

---

## 2. Finding 1: Mission Success Rate – đạt target nhưng không đồng đều giữa sites

**KPI-01 tổng thể: 82.4%** ✅ (target ≥ 80%)

| Site | Success Rate | Missions | vs Target |
|------|-------------|---------|-----------|
| site_lab_c | **91.2%** | 102 | ✅ +11.2pp |
| site_warehouse_a | **83.1%** | 241 | ✅ +3.1pp |
| site_staging_b | **75.3%** | 157 | ❌ -4.7pp |

**Insight:** `site_staging_b` dưới target 4.7 pp. Nguyên nhân điều tra: khu staging có nhiều đối tượng trông giống nhau (tote màu xám), dẫn đến VLM_NO_RECOGNITION cao hơn.

**Recommendation:** Thêm color-coded labels (nhãn màu) lên tote tại site_staging_b để cải thiện VLM recognition.

---

## 3. Finding 2: Failure Pareto – 63% failures do 2 nguyên nhân

| Failure Mode | Count | % Failures | Cumulative % |
|-------------|-------|-----------|-------------|
| VLM_NO_RECOGNITION | 34 | 38.6% | 38.6% |
| STUCK_UNRECOVERED | 22 | 25.0% | 63.6% |
| TIMEOUT | 17 | 19.3% | 83.0% |
| OPERATOR_CANCEL | 11 | 12.5% | 95.5% |
| SAFETY_ABORT | 4 | 4.5% | 100% |

**Insight:** Tập trung vào 2 nguyên nhân đầu sẽ giải quyết 63.6% failures.

- **VLM_NO_RECOGNITION:** Xảy ra nhiều vào ca night (ánh sáng giảm). P(failure | night shift) = 28% vs. P(failure | morning) = 14%.
- **STUCK_UNRECOVERED:** Xảy ra chủ yếu ở góc khu staging_b khi robot bị kẹt giữa 2 pallet.

**Recommendations:**
1. Cài đèn LED bổ sung tại khu staging cho ca night (address VLM_NO_RECOGNITION)
2. Xem xét "keep-out zones" mapping tại góc staging_b (address STUCK)

---

## 4. Finding 3: VLM Latency – ổn định nhưng peak cao vào giờ trưa

**P50: 5,180 ms | P95: 7,943 ms** ✅ (target P95 ≤ 8000 ms – barely passing)

| Giờ | Avg Latency (ms) | P95 (ms) |
|-----|-----------------|---------|
| 06:00–09:00 | 4,950 | 7,200 |
| 09:00–12:00 | 5,100 | 7,800 |
| **12:00–14:00** | **5,890** | **8,420** ❌ |
| 14:00–18:00 | 5,200 | 7,900 |
| 18:00–22:00 | 5,050 | 7,400 |

**Insight:** GPU temperature tăng vào giờ trưa (tương quan Pearson r = 0.71 với latency). Khu server room có thể bị thiếu coolant vào buổi trưa khi nhiệt độ ngoài trời cao.

**Recommendation:** Kiểm tra HVAC của server room, cài alert GPU temp > 78°C.

---

## 5. Finding 4: Safety Events – tần suất chấp nhận được, 0 EMERGENCY_STOP

| Event Type | Count | Rate / 100 missions |
|-----------|-------|---------------------|
| OBSTACLE_DETECTED | 42 | 8.4 |
| SAFETY_STOP | 12 | 2.4 |
| STUCK_DETECTED | 5 | 1.0 |
| NEAR_MISS | 2 | 0.4 |
| **EMERGENCY_STOP** | **0** | **0.0** ✅ |

**Insight:** Không có EMERGENCY_STOP trong toàn bộ 500 missions. Safety system hoạt động đúng. 2 NEAR_MISS xảy ra tại site_staging_b do người đi qua đột ngột.

**Recommendation:** Cân nhắc thêm audible alert khi robot đang APPROACHING để cảnh báo người trong khu vực.

---

## 6. Finding 5: Target Type Difficulty

| Target Type | Recognition Rate | Avg Duration (s) | Success Rate |
|------------|-----------------|-----------------|-------------|
| box | 87.2% | 88s | 86.5% |
| barrel | 84.1% | 93s | 83.2% |
| tote | 73.4% | 108s | 74.8% ❌ |
| pallet | 81.6% | 97s | 80.1% |

**Insight:** `tote` có recognition rate thấp nhất (73.4%) và duration cao nhất (108s). Tote thường có màu đồng nhất và kích thước giống nhau → VLM khó phân biệt.

**Recommendation:** Thêm visual marker (sticker QR hoặc màu sắc) trên tote để cải thiện recognition.

---

## 7. Summary Action Items

| Priority | Action | Expected Impact | Effort |
|----------|--------|----------------|--------|
| HIGH | Thêm đèn LED tại staging_b cho ca night | VLM_NO_RECOGNITION -15pp | Low |
| HIGH | Color-code totes tại staging_b | Tote recognition +10pp | Low |
| MEDIUM | Kiểm tra HVAC server room | P95 latency < 8000ms mọi giờ | Medium |
| MEDIUM | Keep-out zones tại góc staging_b | STUCK_UNRECOVERED -30% | Medium |
| LOW | Audible approach warning | Safety perception improvement | Low |
