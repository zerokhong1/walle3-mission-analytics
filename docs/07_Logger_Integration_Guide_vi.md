# 07. Hướng dẫn tích hợp Logger (Logger Integration Guide)

---

## 1. Tổng quan

File `integration/mission_logger_node.py` là ROS 2 node stub để kết nối WallE3-VLM với analytics pipeline. Khi được deploy, node này subscribe vào các topic của `walle3-vlm` và ghi event log theo schema đã định nghĩa trong doc 02.

---

## 2. Thay đổi cần thiết trong walle3-vlm

### 2.1 vlm_planner.py – thêm normalized publisher

```python
# Thêm vào __init__:
from std_msgs.msg import String
import json, time, uuid

self.planner_state_pub = self.create_publisher(String, '/planner/state', 10)
self.inference_event_pub = self.create_publisher(String, '/inference/event', 10)
self.mission_lifecycle_pub = self.create_publisher(String, '/mission/lifecycle', 10)

# Trong hàm xử lý lệnh (khi nhận command):
def publish_mission_start(self, command_text, target_desc):
    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:8]}",
        "mission_id": self.current_mission_id,
        "robot_id": self.robot_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "category": "MISSION_LIFECYCLE",
        "event_type": "MISSION_START",
        "severity": "INFO",
        "payload": {"command_text": command_text, "target_description": target_desc}
    }
    self.mission_lifecycle_pub.publish(String(data=json.dumps(event)))

# Trước và sau mỗi VLM inference call:
def publish_inference_event(self, start_ts, duration_ms, target_found, confidence):
    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:8]}",
        "mission_id": self.current_mission_id,
        "robot_id": self.robot_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "category": "INFERENCE_EVENT",
        "event_type": "INFERENCE_END",
        "severity": "INFO",
        "payload": {
            "duration_ms": duration_ms,
            "target_found": target_found,
            "confidence": confidence
        }
    }
    self.inference_event_pub.publish(String(data=json.dumps(event)))
```

### 2.2 wander.py – thêm safety event publisher

```python
# Thêm publisher:
self.safety_event_pub = self.create_publisher(String, '/safety/event', 10)
self.controller_mode_pub = self.create_publisher(String, '/controller/mode', 10)

# Khi safety stop xảy ra (trong check_safety()):
def publish_safety_event(self, event_type, distance_m, source):
    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:8]}",
        "mission_id": self.current_mission_id,
        "robot_id": self.robot_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "category": "SAFETY_EVENT",
        "event_type": event_type,
        "severity": "WARNING" if event_type != "EMERGENCY_STOP" else "CRITICAL",
        "payload": {"distance_m": distance_m, "source": source}
    }
    self.safety_event_pub.publish(String(data=json.dumps(event)))
```

---

## 3. mission_logger_node.py – cách hoạt động

Node subscribe vào 6 topics, buffer events trong memory, flush ra CSV/SQLite mỗi 30 giây.

**Topics subscribed:**
- `/mission/lifecycle` → ghi vào `fact_missions` row khi MISSION_END
- `/planner/state` → ghi vào `fact_mission_events`
- `/controller/mode` → ghi vào `fact_mission_events`
- `/inference/event` → ghi vào `fact_inference_events`
- `/safety/event` → ghi vào `fact_safety_events`
- `/operator/event` → ghi vào `fact_mission_events`

**Fallback:** Nếu topic mới chưa có, node có thể parse `/behavior_state` (legacy topic) và cố gắng classify bằng heuristic.

---

## 4. Deployment checklist

- [ ] Copy `mission_logger_node.py` vào `walle_ws/src/walle_demo/`
- [ ] Thêm vào `setup.py` entry_points
- [ ] Thêm vào launch file: `walle_bringup/launch/walle_vlm.launch.py`
- [ ] Đặt `LOG_DIR` environment variable trỏ đến thư mục lưu CSV
- [ ] Test với `ros2 run walle_demo mission_logger_node`
- [ ] Verify CSV được tạo sau 30 giây đầu tiên

---

## 5. Launch file snippet

```python
# Trong walle_vlm.launch.py, thêm:
Node(
    package='walle_demo',
    executable='mission_logger_node',
    name='mission_logger',
    parameters=[{
        'log_dir': '/home/user/walle_logs',
        'flush_interval_s': 30,
        'robot_id': 'robot_01',
        'site_id': 'site_warehouse_a',
    }],
    output='screen'
),
```
