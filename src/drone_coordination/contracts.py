"""Strict v1 adapter contracts and independent delivery-time proposal validation."""
import math
from .geometry import clear, distance


def number(x, name, lower=0, upper=1e9):
    if isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x) or not lower <= x <= upper:
        raise ValueError("invalid " + name)


def point(p, name):
    if not isinstance(p, list) or len(p) != 2:
        raise ValueError("invalid " + name)
    for x in p:
        number(x, name, -1e6, 1e6)


def validate_scenario(s):
    if s.get("schema") != "ae04-scenario-v1" or s.get("frame") != "ENU" or s.get("vehicle_class") != "multirotor":
        raise ValueError("unsupported schema/frame/vehicle class")
    if s.get("dynamics") not in ("kinematic", "acceleration"):
        raise ValueError("unsupported dynamics")
    for key, lo, hi in (("size_m", 20, 1000), ("cell_m", 2, 20), ("dt_s", .1, 2),
                        ("horizon_s", 10, 300), ("speed_m_s", 1, 10), ("accel_m_s2", .1, 10),
                        ("separation_m", 1, 5), ("delay_s", 0, 20), ("dropout", 0, 1),
                        ("localization_sigma_m", 0, 5), ("wind_m_s", 0, 2), ("capacity_wh", 1, 1000),
                        ("hover_w", 1, 10000), ("move_w_per_m_s2", 0, 1000)):
        number(s[key], key, lo, hi)
    if s["horizon_s"] / s["dt_s"] > 1000 or abs(round(s["horizon_s"] / s["dt_s"]) - s["horizon_s"] / s["dt_s"]) > 1e-9:
        raise ValueError("invalid time grid")
    number(s["collision_m"], "collision radius", .1, s["separation_m"])
    number(s["seed"], "seed", 0, 1000000)
    if not isinstance(s["seed"], int):
        raise ValueError("integer seed required")
    faults = s["faults"]
    if faults.get("localization_loss_s") is not None:
        number(faults["localization_loss_s"], "localization loss time", 0, s["horizon_s"])
    if len(s["vehicles"]) not in range(1, 257) or not 1 <= len(s["tasks"]) <= 512:
        raise ValueError("workload cap")
    for box in s["obstacles_m"]:
        if len(box) != 4:
            raise ValueError("invalid box")
        for x in box:
            number(x, "box", 0, s["size_m"])
        if box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError("invalid box order")
    for kind in ("vehicles", "tasks"):
        ids = [x["id"] for x in s[kind]]
        if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            raise ValueError("duplicate/invalid IDs")
        for x in s[kind]:
            point(x["position_m"], "position")
            if not clear(x["position_m"], x["position_m"], s):
                raise ValueError("position outside free space")
            if kind == "vehicles":
                if not x["payloads"] or any(p not in ("camera", "thermal") for p in x["payloads"]):
                    raise ValueError("unknown payload")
                number(x["soc"], "soc", .1, 1)
                point(x["velocity_m_s"], "velocity")
                number(x["timestamp_s"], "initial timestamp", 0, 0)
                number(x["covariance_m2"], "covariance", 0, 25)
                if x["mode"] != "active" or distance(x["velocity_m_s"], [0, 0]) > 0:
                    raise ValueError("v1 fixtures must start stationary and active")
            else:
                number(x["arrival_s"], "arrival", 0, s["horizon_s"])
                number(x["deadline_s"], "deadline", x["arrival_s"], s["horizon_s"])
                number(x["service_s"], "service", .1, 10)
                number(x["area_m2"], "area", 1, 10000)
                number(x["priority"], "priority", 1, 10)
                if x["payload"] not in ("camera", "thermal"):
                    raise ValueError("unknown task payload")
    return s


def validate_plan(plan, states, tasks, s, now, version):
    reasons = []
    if plan.get("schema") != "ae04-plan-v1" or plan.get("frame") != s["frame"]:
        return ["frame_or_schema"]
    for field in ("cutoff_s", "expires_s", "resource_wh", "version"):
        try:
            number(plan.get(field), field)
        except ValueError:
            return ["nonfinite_or_missing_" + field]
    if plan["cutoff_s"] > now or now - plan["cutoff_s"] > 3 or now >= plan["expires_s"]:
        reasons.append("stale")
    if plan["version"] <= version:
        reasons.append("assignment_version")
    if not isinstance(plan["version"], int):
        reasons.append("assignment_version")
    vehicle_map = {x["id"]: x for x in states}
    if len(vehicle_map) != len(states):
        return reasons + ["duplicate_vehicle"]
    for state in states:
        try:
            point(state["position_m"], "state position")
            point(state["velocity_m_s"], "state velocity")
            number(state["soc"], "state soc", 0, 1)
            number(state["timestamp_s"], "state timestamp", now, now)
            number(state["covariance_m2"], "covariance", 0, 25)
        except (KeyError, ValueError):
            return reasons + ["invalid_current_state"]
    task_map = {x["id"]: x for x in tasks}
    assigned = set()
    if not isinstance(plan.get("assignments"), dict):
        return reasons + ["assignment_shape"]
    required_wh = 0.
    for vid, item in plan["assignments"].items():
        if vid not in vehicle_map or not isinstance(item, dict) or item.get("task_id") not in task_map:
            reasons.append("unknown_id")
            continue
        v, task = vehicle_map[vid], task_map[item["task_id"]]
        if task["id"] in assigned:
            reasons.append("duplicate_task")
        assigned.add(task["id"])
        if task["payload"] not in v["payloads"] or v["mode"] != "active":
            reasons.append("unavailable_capability")
        if task.get("completed") or not task["arrival_s"] <= now <= task["deadline_s"]:
            reasons.append("task_unavailable")
        path = item.get("waypoints_m")
        if not isinstance(path, list) or not path or len(path) > 1000:
            reasons.append("trajectory_shape")
            continue
        previous, length = v["position_m"], 0.
        for p in path:
            try:
                point(p, "waypoint")
            except ValueError:
                reasons.append("nonfinite_waypoint")
                break
            if not clear(previous, p, s):
                reasons.append("geometry")
            length += distance(previous, p)
            previous = p
        if distance(previous, task["position_m"]) > .01:
            reasons.append("trajectory_endpoint")
        duration = length / s["speed_m_s"] + task["service_s"]
        energy = duration * (s["hover_w"] + s["move_w_per_m_s2"] * s["speed_m_s"] ** 2) / 3600
        required_wh += energy
        if now + duration > task["deadline_s"] or energy > (v["soc"] - .1) * s["capacity_wh"]:
            reasons.append("resource_or_deadline")
    if plan["resource_wh"] + 1e-8 < required_wh:
        reasons.append("understated_resource")
    return sorted(set(reasons))
