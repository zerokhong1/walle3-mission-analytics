# 09. Nguồn tham khảo & Ghi chú

---

## 1. Nguồn kỹ thuật chính

| # | Nguồn | URL | Dùng cho |
|---|-------|-----|---------|
| 1 | walle3-vlm GitHub | https://github.com/zerokhong1/walle3-vlm | Toàn bộ event taxonomy, KPI |
| 2 | Qwen2.5-VL-3B-Instruct (HuggingFace) | https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct | Latency benchmarks |
| 3 | ROS 2 Jazzy topic documentation | https://docs.ros.org/en/jazzy/Concepts/About-ROS-2-Parameters.html | Logger node design |
| 4 | SQLite documentation | https://www.sqlite.org/docs.html | SQL schema |
| 5 | Metabase documentation | https://www.metabase.com/docs/latest/ | Dashboard spec |

---

## 2. Synthetic Data Assumptions

| Parameter | Giá trị | Ghi chú |
|-----------|---------|---------|
| Tổng missions | 500 | 250 ngày × 2 ca × ~1 mission/giờ |
| VLM latency mean | 5,200 ms | Benchmark Qwen2.5-VL-3B trên RTX 3060 |
| VLM latency std | 1,100 ms | Lognormal distribution |
| Mission success rate | 82% | Target từ BRD doc 03 |
| Safety event rate | 12/100 missions | Estimate từ indoor robot benchmarks |
| Failure mode distribution | VLM 38%, Stuck 25%, Timeout 19%, Cancel 13%, Safety 5% | Estimated từ codebase edge cases |
| Mission duration mean (COMPLETED) | 94s | Inside target ≤ 120s |
| Mission duration std | 28s | |
| Target types | box 40%, tote 30%, pallet 20%, barrel 10% | Warehouse composition estimate |
| Sites | 3 (warehouse_a, staging_b, lab_c) | |
| Robots | 2 (robot_01, robot_02) | |
| Shifts | morning 40%, afternoon 40%, night 20% | |

---

## 3. Limitations

1. **Synthetic data không phản ánh kết quả thực tế** – chỉ dùng cho portfolio/scenario planning.
2. **SQLite PERCENTILE_CONT** không có sẵn trong SQLite chuẩn – view dùng approximation `AVG × 1.3` cho P95. Production nên dùng PostgreSQL.
3. **Logger node chưa được test với live ROS 2 system** – là stub/template.
4. **Dashboard wireframe** chỉ là specification dạng text, chưa được build trong Metabase/Superset thực tế.

---

## 4. Lịch sử tài liệu

| Phiên bản | Ngày | Thay đổi |
|-----------|------|----------|
| 1.0 | 2026-04-17 | Khởi tạo toàn bộ casepack |
