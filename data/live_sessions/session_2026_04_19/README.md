# Live session — 2026-04-19 — VinUni arena (headless Gazebo)

Robot: walle3 | Site: vinuni_arena | Duration: ~10 min

Missions:
- "go to the orange barrel" — abandoned (new command received mid-mission)
- "find the red box"        — SUCCESS, 175.1s, 4 VLM inferences
- "go to the blue chair"    — started, state overlap from previous mission

Schema: event contract v1.0
Known issues:
- fact_mission_events contains raw-frequency rows (pre-dedup fix); use live_sessions data with caution for rate analysis
- fact_safety_events empty: no obstacle/stuck events during this session
- confidence=0.0 for all inferences: Qwen2.5-VL-3B does not output a confidence field; fixed in vlm_planner v2
