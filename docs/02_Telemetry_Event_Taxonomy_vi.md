# 02. Phân loại sự kiện Telemetry (Event Taxonomy & Schema)

---

## 1. Tổng quan Event Categories

| Category | ROS Topic | Nguồn | Tần suất |
|----------|-----------|-------|---------|
| `MISSION_LIFECYCLE` | `/mission/lifecycle` | mission_logger_node | Per mission |
| `PLANNER_STATE` | `/planner/state` | vlm_planner.py | ~6 lần/mission |
| `CONTROLLER_MODE` | `/controller/mode` | wander.py | Nhiều lần/mission |
| `INFERENCE_EVENT` | `/inference/event` | vlm_planner.py | 1–4 lần/mission |
| `SAFETY_EVENT` | `/safety/event` | wander.py safety loop | 0–N lần/mission |
| `OPERATOR_EVENT` | `/operator/event` | language_interface.py | 1+ lần/mission |

---

## 2. Event Schema (JSON contract)

### 2.1 Base Event (mọi event đều kế thừa)

```json
{
  "event_id":    "uuid4",
  "mission_id":  "uuid4 | null",
  "robot_id":    "string",
  "site_id":     "string",
  "timestamp":   "ISO-8601 (UTC)",
  "category":    "MISSION_LIFECYCLE | PLANNER_STATE | CONTROLLER_MODE | INFERENCE_EVENT | SAFETY_EVENT | OPERATOR_EVENT",
  "event_type":  "string (see below)",
  "severity":    "INFO | WARNING | ERROR | CRITICAL",
  "payload":     "object (category-specific)"
}
```

### 2.2 MISSION_LIFECYCLE events

| event_type | Khi nào | payload |
|------------|---------|---------|
| `MISSION_START` | Nhận lệnh đầu tiên hợp lệ | `{command_text, target_description, operator_id}` |
| `MISSION_END` | State → COMPLETED hoặc ABORTED | `{outcome: "COMPLETED"\|"FAILED"\|"ABORTED", duration_s, total_states}` |
| `MISSION_TIMEOUT` | Task quá timeout (mặc định 180s) | `{elapsed_s, last_state}` |

### 2.3 PLANNER_STATE events

| event_type | Từ state | Sang state | payload |
|------------|----------|------------|---------|
| `STATE_IDLE` | bất kỳ | IDLE | `{reason}` |
| `STATE_PLANNING` | IDLE | PLANNING | `{command_text}` |
| `STATE_SEARCHING` | PLANNING | SEARCHING | `{target_bbox: null, scan_count: 0}` |
| `STATE_APPROACHING` | SEARCHING | APPROACHING | `{target_bbox, distance_m}` |
| `STATE_CONFIRMING` | APPROACHING | CONFIRMING | `{distance_m, confidence}` |
| `STATE_COMPLETED` | CONFIRMING | COMPLETED | `{target_matched: bool, final_distance_m}` |
| `STATE_FAILED` | any | IDLE | `{reason, retry_count}` |

### 2.4 CONTROLLER_MODE events

| event_type | Mô tả | payload |
|------------|-------|---------|
| `MODE_VLM_TASK` | Thực thi lệnh VLM | `{linear_vel, angular_vel}` |
| `MODE_CAM_AVOID` | Camera phát hiện vật cản thấp | `{obstacle_type, distance_m}` |
| `MODE_ATTENTION` | Robot dừng quan sát | `{reason}` |
| `MODE_CURIOUS` | Robot quét tìm mục tiêu | `{scan_angle_deg}` |
| `MODE_STUCK_RECOVERY` | Anti-stuck maneuver | `{attempt_count, maneuver_type}` |

### 2.5 INFERENCE_EVENT events

| event_type | Mô tả | payload |
|------------|-------|---------|
| `INFERENCE_START` | VLM inference bắt đầu | `{input_tokens, image_resolution}` |
| `INFERENCE_END` | VLM inference kết thúc | `{duration_ms, output_tokens, target_found: bool, confidence: float}` |
| `INFERENCE_TIMEOUT` | Inference > 15s (error) | `{elapsed_ms}` |
| `INFERENCE_OOM` | GPU out of memory | `{gpu_memory_used_mb}` |

### 2.6 SAFETY_EVENT events

| event_type | Severity | payload |
|------------|----------|---------|
| `OBSTACLE_DETECTED` | INFO | `{distance_m, source: "lidar"\|"camera", angle_deg}` |
| `SAFETY_STOP` | WARNING | `{distance_m, duration_s}` |
| `NEAR_MISS` | WARNING | `{min_distance_m, object_type}` |
| `EMERGENCY_STOP` | CRITICAL | `{trigger: "hardware"\|"software", operator_id}` |
| `STUCK_DETECTED` | WARNING | `{duration_s, location}` |
| `SPEED_VIOLATION` | ERROR | `{measured_vel_ms, limit_ms}` |

### 2.7 OPERATOR_EVENT events

| event_type | Mô tả | payload |
|------------|-------|---------|
| `COMMAND_RECEIVED` | Lệnh mới nhận được | `{raw_text, language: "vi"\|"en", parsed_target}` |
| `COMMAND_UNCLEAR` | VLM không hiểu lệnh | `{raw_text, retry_count}` |
| `TASK_CANCELLED` | Người dùng hủy task | `{reason, state_at_cancel}` |
| `MANUAL_OVERRIDE` | Vận hành viên can thiệp | `{action_type}` |

---

## 3. State Transition Matrix

```
                 ┌──────────┬──────────┬──────────┬────────────┬────────────┬───────────┐
                 │   IDLE   │ PLANNING │SEARCHING │ APPROACHING│ CONFIRMING │ COMPLETED │
┌────────────────┼──────────┼──────────┼──────────┼────────────┼────────────┼───────────┤
│ IDLE           │    -     │ lệnh OK  │          │            │            │           │
│ PLANNING       │ timeout  │    -     │ VLM done │            │            │           │
│ SEARCHING      │ fail×3   │          │    -     │ found bbox │            │           │
│ APPROACHING    │          │          │ lost trk │     -      │ dist ≤0.5m │           │
│ CONFIRMING     │          │          │ mismatch │            │     -      │ confirmed │
│ COMPLETED      │  →IDLE   │          │          │            │            │     -     │
└────────────────┴──────────┴──────────┴──────────┴────────────┴────────────┴───────────┘
```

---

## 4. Naming conventions

| Trường | Convention | Ví dụ |
|--------|------------|-------|
| `event_id` | `evt_` + UUID4 8 chars | `evt_3a7f2b1c` |
| `mission_id` | `msn_` + UUID4 8 chars | `msn_ab12cd34` |
| `robot_id` | `robot_` + 2 digits | `robot_01` |
| `site_id` | `site_` + name | `site_warehouse_a` |
| Timestamps | ISO-8601 UTC | `2026-04-17T08:32:15.123Z` |
| Durations | `_s` suffix = seconds, `_ms` = milliseconds | `duration_s`, `latency_ms` |
