#!/usr/bin/env python3
"""
generate_synthetic_data.py
Generates synthetic WallE3 mission telemetry CSVs.
Output: data/dim_robot.csv, data/dim_site.csv, data/fact_missions.csv,
        data/fact_mission_events.csv, data/fact_safety_events.csv,
        data/fact_inference_events.csv
"""

import csv
import random
import uuid
import os
from datetime import datetime, timedelta

random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
NUM_MISSIONS = 500
START_DATE   = datetime(2025, 10, 1, 6, 0, 0)

ROBOTS = ["robot_01", "robot_02"]
SITES  = ["site_warehouse_a", "site_staging_b", "site_lab_c"]
SHIFTS = ["morning", "afternoon", "night"]
TARGET_TYPES = ["box", "tote", "pallet", "barrel"]
LANGUAGES    = ["vi", "en"]
OPERATORS    = [f"op_{i:02d}" for i in range(1, 6)]

FAILURE_REASONS = [
    "VLM_NO_RECOGNITION", "STUCK_UNRECOVERED", "TIMEOUT",
    "OPERATOR_CANCEL", "SAFETY_ABORT", "HARDWARE_ERROR"
]
FAILURE_WEIGHTS = [0.38, 0.25, 0.19, 0.13, 0.04, 0.01]

SAFETY_EVENT_TYPES = [
    "OBSTACLE_DETECTED", "SAFETY_STOP", "STUCK_DETECTED", "NEAR_MISS", "EMERGENCY_STOP"
]
SAFETY_WEIGHTS = [0.68, 0.20, 0.08, 0.03, 0.01]

# Site-specific success rates
SITE_SUCCESS_RATES = {
    "site_warehouse_a": 0.831,
    "site_staging_b":   0.753,
    "site_lab_c":       0.912,
}
# Night shift penalty
SHIFT_PENALTY = {"morning": 0.0, "afternoon": -0.02, "night": -0.07}
# Target type recognition rates
TARGET_RECOGNITION = {"box": 0.872, "tote": 0.734, "pallet": 0.816, "barrel": 0.841}

COMMANDS = {
    "box": [
        ("vi", "Đi đến thùng màu cam"),
        ("vi", "Tìm thùng các-tông bên trái"),
        ("en", "Go to the orange box"),
        ("en", "Find the cardboard box near the wall"),
    ],
    "tote": [
        ("vi", "Đến chỗ khay màu xám"),
        ("vi", "Tìm khay nhựa ở góc phải"),
        ("en", "Go to the grey tote"),
        ("en", "Find the plastic tote"),
    ],
    "pallet": [
        ("vi", "Đến pallet gỗ phía trước"),
        ("en", "Navigate to the wooden pallet"),
        ("en", "Go to the pallet near zone B"),
    ],
    "barrel": [
        ("vi", "Tìm thùng phi màu xanh"),
        ("en", "Go to the blue barrel"),
        ("en", "Find the barrel in corner"),
    ],
}


def short_id(prefix=""):
    return prefix + uuid.uuid4().hex[:8]


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def vlm_latency_ms(hour, gpu_temp):
    """Simulate VLM latency with hour-of-day and temperature effects."""
    base = 5200
    hour_effect = 400 if 12 <= hour <= 14 else 0
    temp_effect  = max(0, (gpu_temp - 70) * 30)
    noise        = random.gauss(0, 600)
    return max(1500, base + hour_effect + temp_effect + noise)


def gpu_temp(hour):
    """GPU temp varies by time of day."""
    base = 65 + random.gauss(0, 2)
    if 12 <= hour <= 14:
        base += 10
    elif 9 <= hour <= 11:
        base += 5
    return min(90, max(55, base))


# ─────────────────────────────────────────────────────────────
# WRITE dim_robot
# ─────────────────────────────────────────────────────────────
def write_dim_robot():
    path = os.path.join(DATA_DIR, "dim_robot.csv")
    rows = [
        ["robot_id","robot_name","hardware_ver","vlm_model","gpu_model","ros_distro","commissioned_at","status"],
        ["robot_01","WallE3-Alpha","v1.0","Qwen2.5-VL-3B-Instruct","NVIDIA RTX 3060 12GB","jazzy","2025-09-01","active"],
        ["robot_02","WallE3-Beta", "v1.1","Qwen2.5-VL-3B-Instruct","NVIDIA RTX 3060 12GB","jazzy","2025-10-01","active"],
    ]
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"  Written: {path}")


# ─────────────────────────────────────────────────────────────
# WRITE dim_site
# ─────────────────────────────────────────────────────────────
def write_dim_site():
    path = os.path.join(DATA_DIR, "dim_site.csv")
    rows = [
        ["site_id","site_name","site_type","floor_area_m2","cell_width_m","cell_height_m","lighting_lux","location"],
        ["site_warehouse_a","Warehouse Zone A","warehouse",144,12,12,350,"Building 1, Floor 1"],
        ["site_staging_b",  "Staging Zone B",  "staging",   64, 8, 8,280,"Building 2, Floor 1"],
        ["site_lab_c",      "Lab Zone C",      "lab",       36, 6, 6,500,"Building 3, Floor 1"],
    ]
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"  Written: {path}")


# ─────────────────────────────────────────────────────────────
# GENERATE MISSIONS + EVENTS
# ─────────────────────────────────────────────────────────────
def generate():
    missions        = []
    mission_events  = []
    safety_events   = []
    inference_events = []

    # Distribute missions across 250 days
    day_offset = 0
    missions_per_day = NUM_MISSIONS // 250

    for mission_idx in range(NUM_MISSIONS):
        # Advance ~1 day every missions_per_day missions
        day_offset = mission_idx // missions_per_day

        shift = random.choices(SHIFTS, weights=[0.40, 0.40, 0.20])[0]
        shift_hour_start = {"morning": 6, "afternoon": 13, "night": 21}[shift]
        hour = shift_hour_start + random.randint(0, 7)
        minute = random.randint(0, 59)
        start_dt = START_DATE + timedelta(days=day_offset, hours=hour - 6, minutes=minute)

        robot_id = random.choice(ROBOTS)
        site_id  = random.choices(SITES, weights=[0.48, 0.31, 0.21])[0]
        target_type = random.choices(TARGET_TYPES, weights=[0.40, 0.30, 0.20, 0.10])[0]
        lang_cmd = random.choice(COMMANDS[target_type])
        lang, cmd_text = lang_cmd

        # Determine outcome
        base_sr     = SITE_SUCCESS_RATES[site_id]
        penalty     = SHIFT_PENALTY[shift]
        recog_rate  = TARGET_RECOGNITION[target_type]
        success_prob = (base_sr + penalty) * recog_rate / 0.85  # normalize
        success_prob = min(0.95, max(0.55, success_prob))
        outcome = "COMPLETED" if random.random() < success_prob else random.choices(
            ["FAILED","TIMEOUT","ABORTED"], weights=[0.65, 0.25, 0.10])[0]

        # Failure reason
        failure_reason = None
        if outcome != "COMPLETED":
            failure_reason = random.choices(FAILURE_REASONS, weights=FAILURE_WEIGHTS)[0]

        # Duration
        if outcome == "COMPLETED":
            dur = max(30, random.gauss(94, 28))
        elif outcome == "TIMEOUT":
            dur = 180 + random.uniform(0, 20)
        else:
            dur = random.uniform(15, 150)

        end_dt = start_dt + timedelta(seconds=dur)

        # Retry count
        retry_count = 0
        if outcome == "COMPLETED" and random.random() < 0.35:
            retry_count = random.randint(1, 3)

        # Safety events count
        n_safety = 0
        if random.random() < 0.12:
            n_safety = random.randint(1, 3)

        # Inference count
        n_infer = 1 + retry_count + (1 if outcome == "COMPLETED" else 0)

        mission_id = short_id("msn_")
        operator_id = random.choice(OPERATORS)
        total_states = 4 + retry_count + (2 if outcome == "COMPLETED" else 0)

        missions.append({
            "mission_id": mission_id,
            "robot_id": robot_id,
            "site_id": site_id,
            "operator_id": operator_id,
            "start_ts": iso(start_dt),
            "end_ts": iso(end_dt),
            "duration_s": round(dur, 1),
            "outcome": outcome,
            "failure_reason": failure_reason or "",
            "target_description": cmd_text,
            "target_type": target_type,
            "command_language": lang,
            "retry_count": retry_count,
            "total_states": total_states,
            "inference_count": n_infer,
            "safety_event_count": n_safety,
            "shift": shift,
        })

        # ── Mission events (state transitions) ──
        states_seq = ["STATE_PLANNING", "STATE_SEARCHING", "STATE_APPROACHING",
                      "STATE_CONFIRMING", "STATE_COMPLETED" if outcome == "COMPLETED" else "STATE_FAILED"]
        t = start_dt + timedelta(seconds=2)
        for state in states_seq:
            state_dur = random.uniform(3, min(dur * 0.3, 40))
            mission_events.append({
                "event_id": short_id("evt_"),
                "mission_id": mission_id,
                "robot_id": robot_id,
                "site_id": site_id,
                "timestamp": iso(t),
                "category": "PLANNER_STATE",
                "event_type": state,
                "severity": "INFO",
                "duration_s": round(state_dur, 1),
                "payload_json": "{}",
            })
            t += timedelta(seconds=state_dur)

        # Operator command event
        mission_events.append({
            "event_id": short_id("evt_"),
            "mission_id": mission_id,
            "robot_id": robot_id,
            "site_id": site_id,
            "timestamp": iso(start_dt),
            "category": "OPERATOR_EVENT",
            "event_type": "COMMAND_RECEIVED",
            "severity": "INFO",
            "duration_s": 0,
            "payload_json": f'{{"raw_text":"{cmd_text}","language":"{lang}"}}',
        })

        # ── Inference events ──
        t_infer = start_dt + timedelta(seconds=3)
        for i in range(n_infer):
            temp_c = gpu_temp(hour)
            lat    = vlm_latency_ms(hour, temp_c)
            found  = 1 if (i == n_infer - 1 and outcome == "COMPLETED") or random.random() < TARGET_RECOGNITION[target_type] else 0
            conf   = round(random.uniform(0.6, 0.95) if found else random.uniform(0.1, 0.55), 3)
            inf_outcome = "SUCCESS" if found else ("TIMEOUT" if lat > 12000 else "NO_MATCH")
            inference_events.append({
                "event_id": short_id("evt_"),
                "mission_id": mission_id,
                "robot_id": robot_id,
                "timestamp": iso(t_infer),
                "duration_ms": round(lat, 0),
                "target_found": found,
                "confidence": conf,
                "retry_number": i,
                "gpu_temp_c": round(temp_c, 1),
                "gpu_memory_mb": round(random.uniform(1800, 2100), 0),
                "outcome": inf_outcome,
            })
            t_infer += timedelta(milliseconds=lat + random.uniform(500, 2000))

        # ── Safety events ──
        for _ in range(n_safety):
            ev_type = random.choices(SAFETY_EVENT_TYPES, weights=SAFETY_WEIGHTS)[0]
            severity = {"OBSTACLE_DETECTED": "INFO", "SAFETY_STOP": "WARNING",
                        "STUCK_DETECTED": "WARNING", "NEAR_MISS": "WARNING",
                        "EMERGENCY_STOP": "CRITICAL"}[ev_type]
            t_safe = start_dt + timedelta(seconds=random.uniform(10, dur - 5))
            safety_events.append({
                "event_id": short_id("evt_"),
                "mission_id": mission_id,
                "robot_id": robot_id,
                "site_id": site_id,
                "timestamp": iso(t_safe),
                "event_type": ev_type,
                "severity": severity,
                "distance_m": round(random.uniform(0.12, 1.5), 2),
                "source": random.choice(["lidar", "camera"]),
                "duration_s": round(random.uniform(0.5, 5.0), 1),
                "resolved": 1,
            })

    return missions, mission_events, safety_events, inference_events


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  Written: {path}  ({len(rows)} rows)")


def main():
    print("Generating synthetic data...")
    write_dim_robot()
    write_dim_site()

    missions, mission_events, safety_events, inference_events = generate()

    write_csv(os.path.join(DATA_DIR, "fact_missions.csv"), missions, list(missions[0].keys()))
    write_csv(os.path.join(DATA_DIR, "fact_mission_events.csv"), mission_events, list(mission_events[0].keys()))
    write_csv(os.path.join(DATA_DIR, "fact_safety_events.csv"), safety_events, list(safety_events[0].keys()))
    write_csv(os.path.join(DATA_DIR, "fact_inference_events.csv"), inference_events, list(inference_events[0].keys()))

    print(f"\nDone. {len(missions)} missions, {len(mission_events)} events, "
          f"{len(safety_events)} safety events, {len(inference_events)} inference events.")


if __name__ == "__main__":
    main()
