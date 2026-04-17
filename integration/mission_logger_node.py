#!/usr/bin/env python3
"""
mission_logger_node.py – WallE3 Mission Analytics Logger
ROS 2 node stub that subscribes to analytics topics and writes event logs.

Deploy: copy to walle_ws/src/walle_demo/ and add to setup.py entry_points.
Usage:  ros2 run walle_demo mission_logger_node

Parameters (set via ros2 param or launch file):
  log_dir           (str)  : directory to write CSV logs (default: ~/walle_logs)
  flush_interval_s  (int)  : seconds between CSV flushes (default: 30)
  robot_id          (str)  : robot identifier (default: robot_01)
  site_id           (str)  : site identifier (default: site_warehouse_a)
"""

import os
import csv
import json
import uuid
import time
import threading
from datetime import datetime, timezone

# ── Conditional ROS 2 import (graceful degradation for offline use) ──
try:
    import rclpy
    from rclpy.node import Node
    from std_msgs.msg import String
    ROS2_AVAILABLE = True
except ImportError:
    ROS2_AVAILABLE = False
    print("WARNING: rclpy not available. Running in STUB mode (no actual subscription).")


# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

def short_id(prefix=""):
    return prefix + uuid.uuid4().hex[:8]


# ─────────────────────────────────────────────────────────────
# CSV WRITER (thread-safe)
# ─────────────────────────────────────────────────────────────

class CSVLogger:
    SCHEMAS = {
        "fact_missions": [
            "mission_id","robot_id","site_id","operator_id",
            "start_ts","end_ts","duration_s","outcome","failure_reason",
            "target_description","target_type","command_language",
            "retry_count","total_states","inference_count",
            "safety_event_count","shift",
        ],
        "fact_mission_events": [
            "event_id","mission_id","robot_id","site_id",
            "timestamp","category","event_type","severity","duration_s","payload_json",
        ],
        "fact_safety_events": [
            "event_id","mission_id","robot_id","site_id",
            "timestamp","event_type","severity","distance_m","source","duration_s","resolved",
        ],
        "fact_inference_events": [
            "event_id","mission_id","robot_id","timestamp",
            "duration_ms","target_found","confidence","retry_number",
            "gpu_temp_c","gpu_memory_mb","outcome",
        ],
    }

    def __init__(self, log_dir):
        os.makedirs(log_dir, exist_ok=True)
        self.log_dir = log_dir
        self._lock   = threading.Lock()
        self._buffers = {table: [] for table in self.SCHEMAS}
        self._writers = {}
        self._files   = {}
        self._init_files()

    def _init_files(self):
        for table, cols in self.SCHEMAS.items():
            path = os.path.join(self.log_dir, f"{table}.csv")
            write_header = not os.path.exists(path)
            f = open(path, "a", newline="", encoding="utf-8")
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            if write_header:
                w.writeheader()
            self._files[table]   = f
            self._writers[table] = w

    def append(self, table, row):
        with self._lock:
            self._buffers[table].append(row)

    def flush(self):
        with self._lock:
            for table, rows in self._buffers.items():
                if rows:
                    self._writers[table].writerows(rows)
                    self._files[table].flush()
                    self._buffers[table] = []

    def close(self):
        self.flush()
        for f in self._files.values():
            f.close()


# ─────────────────────────────────────────────────────────────
# MISSION STATE TRACKER
# ─────────────────────────────────────────────────────────────

class MissionTracker:
    """Tracks in-flight mission state to correlate events."""

    def __init__(self):
        self.current_mission_id = None
        self.start_ts           = None
        self.start_epoch        = None
        self.retry_count        = 0
        self.safety_count       = 0
        self.inference_count    = 0
        self.total_states       = 0
        self.last_command       = ""
        self.target_type        = "unknown"
        self.command_language   = "vi"

    def start(self, command_text, target_type="unknown", language="vi"):
        self.current_mission_id = short_id("msn_")
        self.start_ts           = utc_now()
        self.start_epoch        = time.time()
        self.retry_count        = 0
        self.safety_count       = 0
        self.inference_count    = 0
        self.total_states       = 0
        self.last_command       = command_text
        self.target_type        = target_type
        self.command_language   = language
        return self.current_mission_id

    def end(self, outcome, failure_reason=""):
        duration_s = round(time.time() - self.start_epoch, 1) if self.start_epoch else None
        return {
            "mission_id":        self.current_mission_id,
            "start_ts":          self.start_ts,
            "end_ts":            utc_now(),
            "duration_s":        duration_s,
            "outcome":           outcome,
            "failure_reason":    failure_reason,
            "target_description": self.last_command,
            "target_type":       self.target_type,
            "command_language":  self.command_language,
            "retry_count":       self.retry_count,
            "total_states":      self.total_states,
            "inference_count":   self.inference_count,
            "safety_event_count": self.safety_count,
        }


# ─────────────────────────────────────────────────────────────
# LOGGER NODE
# ─────────────────────────────────────────────────────────────

if ROS2_AVAILABLE:
    class MissionLoggerNode(Node):

        TOPICS = {
            "/mission/lifecycle":  "on_mission_lifecycle",
            "/planner/state":      "on_planner_state",
            "/controller/mode":    "on_controller_mode",
            "/inference/event":    "on_inference_event",
            "/safety/event":       "on_safety_event",
            "/operator/event":     "on_operator_event",
            # Legacy fallback
            "/behavior_state":     "on_behavior_state_legacy",
        }

        def __init__(self):
            super().__init__("mission_logger_node")

            # Parameters
            self.declare_parameter("log_dir",          os.path.expanduser("~/walle_logs"))
            self.declare_parameter("flush_interval_s", 30)
            self.declare_parameter("robot_id",         "robot_01")
            self.declare_parameter("site_id",          "site_warehouse_a")

            log_dir         = self.get_parameter("log_dir").value
            flush_interval  = self.get_parameter("flush_interval_s").value
            self.robot_id   = self.get_parameter("robot_id").value
            self.site_id    = self.get_parameter("site_id").value

            self.logger_csv = CSVLogger(log_dir)
            self.tracker    = MissionTracker()

            # Subscribe to all analytics topics
            for topic, callback_name in self.TOPICS.items():
                self.create_subscription(String, topic, getattr(self, callback_name), 10)

            # Periodic flush timer
            self.create_timer(float(flush_interval), self._flush_timer)
            self.get_logger().info(f"MissionLoggerNode started. log_dir={log_dir}")

        # ── Lifecycle ──────────────────────────────────────────

        def on_mission_lifecycle(self, msg):
            event = json.loads(msg.data)
            ev_type = event.get("event_type")

            if ev_type == "MISSION_START":
                payload = event.get("payload", {})
                self.tracker.start(
                    command_text=payload.get("command_text", ""),
                    target_type=payload.get("target_type", "unknown"),
                    language=payload.get("language", "vi"),
                )
                self._log_event(event)

            elif ev_type == "MISSION_END":
                payload = event.get("payload", {})
                mission_row = self.tracker.end(
                    outcome=payload.get("outcome", "UNKNOWN"),
                    failure_reason=payload.get("failure_reason", ""),
                )
                mission_row.update({
                    "robot_id": self.robot_id,
                    "site_id":  self.site_id,
                    "operator_id": event.get("operator_id", ""),
                    "shift":    self._current_shift(),
                })
                self.logger_csv.append("fact_missions", mission_row)
                self._log_event(event)

        # ── Planner / Controller / Operator ────────────────────

        def on_planner_state(self, msg):
            event = json.loads(msg.data)
            self.tracker.total_states += 1
            self._log_event(event)

        def on_controller_mode(self, msg):
            self._log_event(json.loads(msg.data))

        def on_operator_event(self, msg):
            event = json.loads(msg.data)
            if event.get("event_type") == "COMMAND_RECEIVED":
                payload = event.get("payload", {})
                self.tracker.start(
                    command_text=payload.get("raw_text", ""),
                    language=payload.get("language", "vi"),
                )
            self._log_event(event)

        # ── Inference ──────────────────────────────────────────

        def on_inference_event(self, msg):
            event = json.loads(msg.data)
            if event.get("event_type") == "INFERENCE_END":
                self.tracker.inference_count += 1
                payload = event.get("payload", {})
                self.logger_csv.append("fact_inference_events", {
                    "event_id":      short_id("evt_"),
                    "mission_id":    self.tracker.current_mission_id,
                    "robot_id":      self.robot_id,
                    "timestamp":     event.get("timestamp", utc_now()),
                    "duration_ms":   payload.get("duration_ms", 0),
                    "target_found":  1 if payload.get("target_found") else 0,
                    "confidence":    payload.get("confidence", 0.0),
                    "retry_number":  self.tracker.inference_count - 1,
                    "gpu_temp_c":    payload.get("gpu_temp_c"),
                    "gpu_memory_mb": payload.get("gpu_memory_mb"),
                    "outcome":       payload.get("outcome", "SUCCESS"),
                })

        # ── Safety ─────────────────────────────────────────────

        def on_safety_event(self, msg):
            event = json.loads(msg.data)
            self.tracker.safety_count += 1
            payload = event.get("payload", {})
            self.logger_csv.append("fact_safety_events", {
                "event_id":   short_id("evt_"),
                "mission_id": self.tracker.current_mission_id,
                "robot_id":   self.robot_id,
                "site_id":    self.site_id,
                "timestamp":  event.get("timestamp", utc_now()),
                "event_type": event.get("event_type"),
                "severity":   event.get("severity", "INFO"),
                "distance_m": payload.get("distance_m"),
                "source":     payload.get("source", "unknown"),
                "duration_s": payload.get("duration_s", 0),
                "resolved":   1,
            })

        # ── Legacy fallback ────────────────────────────────────

        def on_behavior_state_legacy(self, msg):
            """Parse the legacy /behavior_state topic (best-effort classification)."""
            state = msg.data.strip()
            PLANNER_STATES   = {"IDLE","PLANNING","SEARCHING","APPROACHING","CONFIRMING","COMPLETED"}
            CONTROLLER_MODES = {"VLM_TASK","CAM_AVOID","ATTENTION","CURIOUS"}
            if state in PLANNER_STATES:
                cat, ev = "PLANNER_STATE",  f"STATE_{state}"
            elif state in CONTROLLER_MODES:
                cat, ev = "CONTROLLER_MODE", f"MODE_{state}"
            else:
                cat, ev = "UNKNOWN", state

            self.logger_csv.append("fact_mission_events", {
                "event_id":    short_id("evt_"),
                "mission_id":  self.tracker.current_mission_id,
                "robot_id":    self.robot_id,
                "site_id":     self.site_id,
                "timestamp":   utc_now(),
                "category":    cat,
                "event_type":  ev,
                "severity":    "INFO",
                "duration_s":  None,
                "payload_json": '{"source":"legacy_behavior_state"}',
            })

        # ── Internal ───────────────────────────────────────────

        def _log_event(self, event):
            self.logger_csv.append("fact_mission_events", {
                "event_id":    event.get("event_id", short_id("evt_")),
                "mission_id":  event.get("mission_id", self.tracker.current_mission_id),
                "robot_id":    self.robot_id,
                "site_id":     self.site_id,
                "timestamp":   event.get("timestamp", utc_now()),
                "category":    event.get("category", "UNKNOWN"),
                "event_type":  event.get("event_type", "UNKNOWN"),
                "severity":    event.get("severity", "INFO"),
                "duration_s":  event.get("duration_s"),
                "payload_json": json.dumps(event.get("payload", {})),
            })

        def _current_shift(self):
            hour = datetime.now().hour
            if   6 <= hour < 14:  return "morning"
            elif 14 <= hour < 22: return "afternoon"
            else:                 return "night"

        def _flush_timer(self):
            self.logger_csv.flush()
            self.get_logger().debug("CSV flushed.")

        def destroy_node(self):
            self.logger_csv.close()
            super().destroy_node()


def main(args=None):
    if not ROS2_AVAILABLE:
        print("rclpy not available. This node requires ROS 2 to run.")
        print("For offline testing, use: python analysis/generate_synthetic_data.py")
        return
    rclpy.init(args=args)
    node = MissionLoggerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
