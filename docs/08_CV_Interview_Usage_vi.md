# 08. Hướng dẫn trình bày trong CV & phỏng vấn

---

## 1. Cách mô tả trên CV

### Vị trí: Robotics Business Analyst / Deployment Analyst

```
WallE3-VLM Mission Analytics                              2026
─────────────────────────────────────────────────────────────
• Thiết kế event taxonomy cho hệ thống robot tự hành (6 event
  categories, 20+ event types) dựa trên kiến trúc ROS 2 dual-loop
• Xây dựng normalized SQL data model (4 fact/dim tables, 6 views)
  để tracking 10 KPI bao gồm task success rate, VLM latency, và
  safety event rate
• Phát hiện vấn đề overloaded topic /behavior_state và đề xuất
  phân tách thành /planner/state + /controller/mode
• Phân tích 500 synthetic missions → xác định top failure mode
  (VLM_NO_RECOGNITION 38%) và đề xuất cải tiến lighting threshold
• Thiết kế 4 dashboard specs cho 5 persona (Manager, Engineer,
  Safety Officer, PM)
Tech stack: Python · SQLite · SQL · Pandas · Matplotlib · ROS 2
```

### Vị trí: Data Analyst / Operations Analyst (không robotics)

```
WallE3 Autonomous Robot Analytics                         2026
─────────────────────────────────────────────────────────────
• Thiết kế data pipeline từ IoT event stream → SQL warehouse
  → dashboard cho hệ thống autonomous ground robot
• Viết SQL views và KPI queries phục vụ 4 stakeholder personas
• Tạo synthetic dataset (500 missions, ~8000 events) và thực hiện
  exploratory analysis để tìm actionable insights
• Spec dashboard Metabase/Superset với wireframe và chart types
Tech stack: Python · SQLite · Pandas · Matplotlib
```

---

## 2. Script phỏng vấn (2 phút pitch)

> "Tôi xây dựng prototype robot tự hành WallE3 sử dụng Vision-Language Model để nhận lệnh bằng tiếng Việt và điều hướng trong kho bãi.
>
> Nhưng tôi nhận ra một vấn đề: sau khi robot chạy, tôi không có cách nào đo được hiệu suất thực sự. Codebase publish một topic `/behavior_state` nhưng nó trộn lẫn planner state và controller mode, không phân tách được cho analytics.
>
> Vì vậy tôi xây dựng thêm analytics layer:
> Đầu tiên, tôi thiết kế event taxonomy với 6 categories tách biệt.
> Sau đó tôi tạo SQL data model với fact table và views cho 10 KPI.
> Tôi generate 500 synthetic missions và tìm ra rằng 38% thất bại do VLM không nhận dạng được đối tượng — insight này trực tiếp dẫn đến recommendation về ngưỡng ánh sáng tối thiểu.
> Cuối cùng tôi viết ROS 2 logger stub để khi deploy thực tế, pipeline có thể kết nối ngay với live data.
>
> Điều này cho thấy tôi có thể cầu nối giữa kỹ thuật robotics và yêu cầu business analytics."

---

## 3. Câu hỏi phỏng vấn thường gặp và cách trả lời

### Q: "Em tự sinh data hay có data thực?"

> "Data là synthetic, nhưng được thiết kế dựa trên behavior thực của code. Distribution của VLM latency (P50 ~5s, P95 ~8s) khớp với benchmark của Qwen2.5-VL-3B trên RTX 3060. Failure mode categories được rút ra từ edge cases trong codebase thực tế. Khi deploy thực, `mission_logger_node.py` sẽ thay thế data synthetic bằng live data mà không cần thay đổi schema."

### Q: "Em có thể chạy SQL query không?"

> "Có, SQLite database đã prebuilt trong `db/`. Tôi có thể show live query ngay bây giờ." 
> → Mở terminal, chạy: `sqlite3 db/walle3_mission_analytics.sqlite ".read sql/04_sample_queries.sql"`

### Q: "Tại sao chọn SQLite không phải PostgreSQL?"

> "SQLite phù hợp cho pilot scale (~500 missions/ngày) và cho phép ai cũng mở file mà không cần setup server. Schema được thiết kế chuẩn SQL, migrate sang PostgreSQL chỉ cần thay đổi connection string và một vài syntax nhỏ (ví dụ PERCENTILE_CONT thay cho approximation hiện tại)."

### Q: "KPI nào em nghĩ quan trọng nhất?"

> "Với deployment phase 1, tôi ưu tiên theo thứ tự: (1) Safety Event Rate – zero-tolerance với EMERGENCY_STOP; (2) Mission Success Rate – baseline để chứng minh ROI; (3) VLM Latency P95 – trực tiếp ảnh hưởng đến user experience. Ba KPI này đủ để ra quyết định go/no-go production."

---

## 4. Artifacts để show trong interview

| Thứ tự | Artifact | Thời gian | Mục đích |
|--------|----------|-----------|----------|
| 1 | `outputs/chart_success_rate_by_site.png` | 30 giây | Visual impact ngay đầu |
| 2 | `outputs/chart_failure_pareto.png` | 1 phút | Show analytical insight |
| 3 | `docs/04_SQL_Data_Model_vi.md` (ERD + views) | 2 phút | Technical depth |
| 4 | Live SQL query trên SQLite | 1 phút | Prove it works |
| 5 | `docs/02_Telemetry_Event_Taxonomy_vi.md` | 2 phút | System design thinking |
