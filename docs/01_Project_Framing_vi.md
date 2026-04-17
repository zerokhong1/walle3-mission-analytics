# 01. Đóng khung dự án (Project Framing)

**Dự án:** WallE3-VLM Mission Analytics  
**Phiên bản:** 1.0 | **Ngày:** 2026-04-17

---

## 1. Bối cảnh kỹ thuật

WallE3-VLM ([repo gốc](https://github.com/zerokhong1/walle3-vlm)) là robot tự hành chạy ROS 2 Jazzy tích hợp **Qwen2.5-VL-3B-Instruct** để nhận lệnh ngôn ngữ tự nhiên và điều hướng đến đối tượng mục tiêu.

**Kiến trúc dual-loop hiện tại:**

```
Fast Loop (50 Hz)          Slow Loop (~0.1–0.2 Hz)
─────────────────          ───────────────────────
wander.py                  vlm_planner.py
  ├─ LiDAR safety             ├─ Camera capture
  ├─ Camera obstacle          ├─ Qwen2.5-VL inference
  ├─ Anti-stuck recovery      └─ Publishes /behavior_state
  └─ Publishes /behavior_state        (PLANNING/SEARCHING/COMPLETED)
       (VLM_TASK/CAM_AVOID/CURIOUS)
```

**Vấn đề analytics:** cả hai node đều publish `/behavior_state` → topic bị overloaded, không thể phân biệt **planner state** và **controller mode** từ telemetry thuần túy.

---

## 2. Vấn đề kinh doanh (Business Problem)

| # | Câu hỏi của Stakeholder | Không có analytics |
|---|------------------------|-------------------|
| 1 | "Robot có hoàn thành được nhiệm vụ không?" | Chỉ biết qua quan sát trực tiếp |
| 2 | "Nguyên nhân thất bại phổ biến nhất là gì?" | Không có dữ liệu phân loại |
| 3 | "VLM mất bao lâu để inference?" | Chỉ đọc được qua terminal log |
| 4 | "Khu vực nào có nhiều sự kiện an toàn nhất?" | Không có spatial analytics |
| 5 | "Hiệu suất có cải thiện theo thời gian không?" | Không có trend analysis |

---

## 3. Giải pháp analytics đề xuất

### 3.1 Phân tách event stream

| Stream hiện tại | Stream đề xuất |
|----------------|----------------|
| `/behavior_state` (mixed) | `/planner/state` → planner state transitions |
| | `/controller/mode` → controller mode transitions |
| | `/inference/event` → VLM inference start/end |
| | `/safety/event` → obstacle, e-stop, near-miss |
| | `/operator/event` → command received, cancel |
| | `/mission/lifecycle` → mission start/end |

### 3.2 Kiến trúc analytics

```mermaid
flowchart LR
    subgraph ROS2["ROS 2 Runtime"]
        BP["/behavior_state\n(existing)"]
        PS["/planner/state\n(new)"]
        CM["/controller/mode\n(new)"]
        IE["/inference/event\n(new)"]
        SE["/safety/event\n(new)"]
        ML["/mission/lifecycle\n(new)"]
    end

    subgraph Logger["mission_logger_node.py"]
        EL[Event Log\n(raw JSON)]
    end

    subgraph Analytics["Analytics Layer"]
        CSV[CSV / SQLite]
        SQL[SQL Views + KPIs]
        DASH[Dashboard]
    end

    PS --> Logger
    CM --> Logger
    IE --> Logger
    SE --> Logger
    ML --> Logger
    BP -.->|legacy fallback| Logger
    Logger --> CSV --> SQL --> DASH
```

---

## 4. Scope dự án analytics

### Trong phạm vi
- Event taxonomy và schema definition
- Synthetic telemetry generation (500 missions, ~8000 events)
- SQL data model với fact + dimension tables
- 5 KPI chính + SQL views
- Dashboard wireframe (Metabase / Grafana / Superset)
- ROS 2 logger stub để kết nối live data sau này
- Synthetic findings & insights report

### Ngoài phạm vi
- Real-time streaming dashboard (Phase 2)
- ML anomaly detection (Phase 3)
- Multi-robot fleet analytics (Phase 3)

---

## 5. Personas và câu hỏi phân tích

| Persona | Câu hỏi phân tích chính |
|---------|------------------------|
| **Quản lý kho** | Task completion rate theo ngày/ca/khu vực? |
| **Kỹ sư hệ thống** | VLM latency distribution? Failure mode breakdown? |
| **An toàn lao động** | Safety event frequency và severity trend? |
| **PM / Business Sponsor** | ROI tracking: thời gian tiết kiệm vs mục tiêu? |
| **AI Engineer** | Recognition accuracy trên từng loại đối tượng? |

---

## 6. Giá trị portfolio

Dự án này chứng minh khả năng:
1. **Data modeling** – thiết kế fact/dimension schema từ event stream thực tế
2. **SQL analytics** – viết views và KPI queries có thể deploy ngay
3. **Telemetry design** – hiểu ROS 2 topic architecture và đề xuất cải tiến
4. **Business translation** – chuyển robot logs thành business insights
5. **Dashboard thinking** – spec dashboard từ góc nhìn stakeholder
