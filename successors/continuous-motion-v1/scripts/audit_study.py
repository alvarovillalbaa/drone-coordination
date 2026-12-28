"""Source-bound additional measurement under unchanged original latency inputs."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import math
from pathlib import Path
import platform
import sys
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "src"), str(ROOT / "src"), str(ROOT / "scripts")]
import continuous_motion as cm
from common import read, write, digest, encoded, compare
from study import bindings
from replay import RecordedClock
from drone_coordination.allocation import METHODS
from drone_coordination.geometry import swept_distance
from drone_coordination.contracts import validate_scenario
from drone_coordination.simulation import run


def sha_value(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def source_paths():
    return sorted([*HERE.glob("src/*.py"), *HERE.glob("scripts/*.py"),
                   *HERE.glob("tests/*.py"), HERE / "protocol.json"])


def input_paths():
    return [ROOT / name for name in ["experiments/main-v1/freeze.json", "experiments/main-v1/protocol.json",
            "experiments/main-v1/cases.json.gz", "experiments/main-v1/allocators.json",
            "experiments/replay-v2.json", "results/main-v1/receipt.json",
            "results/main-v1/runs.json.gz", "results/main-v1/timings.json"]]


def check_original():
    target = bindings("main-v1")
    replay_protocol = read(ROOT / "experiments/replay-v2.json")
    for name, sha in replay_protocol["source_bindings"].items():
        if digest(ROOT / name) != sha:
            raise ValueError("original replay source changed: " + name)
    receipt = read(ROOT / "results/main-v1/receipt.json")
    if digest(target / "freeze.json") != receipt["freeze_sha256"]:
        raise ValueError("original freeze/receipt mismatch")
    for name, field in [("runs.json.gz", "runs_sha256"), ("timings.json", "timings_sha256")]:
        if digest(ROOT / "results/main-v1" / name) != receipt[field]:
            raise ValueError("original evidence digest mismatch: " + name)
    return target


def freeze():
    if (HERE / "freeze.json").exists():
        raise ValueError("successor freeze is immutable")
    check_original()
    write(HERE / "freeze.json", {"version": cm.VERSION, "frozen_at": datetime.now(timezone.utc).isoformat(),
          "source": {str(p.relative_to(ROOT)): digest(p) for p in source_paths()},
          "inputs": {str(p.relative_to(ROOT)): digest(p) for p in input_paths()}})


def check_bindings():
    frozen = read(HERE / "freeze.json")
    if frozen["version"] != cm.VERSION:
        raise ValueError("successor version mismatch")
    if set(frozen["source"]) != {str(p.relative_to(ROOT)) for p in source_paths()}:
        raise ValueError("successor source inventory changed")
    for group in ("source", "inputs"):
        for name, sha in frozen[group].items():
            if digest(ROOT / name) != sha:
                raise ValueError("successor binding mismatch: " + name)
    check_original()


def unique_index(rows, key, label):
    out = {}
    for row in rows:
        slot = key(row)
        if slot in out:
            raise ValueError("duplicate " + label + ": " + str(slot))
        out[slot] = row
    return out


def load_matrix():
    target = check_original()
    cases = read(target / "cases.json.gz")
    case_map = unique_index(cases, lambda s: s["id"], "scenario")
    rows = read(ROOT / "results/main-v1/runs.json.gz")
    if any(r["status"] != "completed_execution" for r in rows):
        raise ValueError("original incomplete/failure evidence cannot be converted to completed")
    row_map = unique_index(rows, lambda r: (r["result"]["scenario_id"], r["arm"]), "outcome")
    time_map = unique_index(read(ROOT / "results/main-v1/timings.json")["rows"],
                            lambda r: (r["scenario_id"], r["arm"]), "latency")
    expected_all = {(s["id"], m) for s in cases for m in METHODS}
    expected_all |= {(s["id"], "learned-" + a) for s in cases if s["dynamics"] == "kinematic"
                     for a in ("no-memory", "no-filter", "no-reciprocal", "no-comm-fault")}
    if set(row_map) != expected_all or set(time_map) != expected_all or len(expected_all) != 480:
        raise ValueError("original registered matrix incomplete or unexpected")
    selected = [s for s in cases if s["dynamics"] == "acceleration"]
    if len(selected) != 24 or {len(s["vehicles"]) for s in selected} != {2, 8}:
        raise ValueError("unexpected acceleration cohort")
    return selected, row_map, time_map, read(target / "allocators.json")


def audit_frames(s, frames):
    s = validate_scenario(deepcopy(s))
    if s["dynamics"] != "acceleration":
        raise ValueError("this successor supports acceleration traces only")
    dt = cm.number(s["dt_s"])
    steps = round(s["horizon_s"] / s["dt_s"])
    n = len(s["vehicles"])
    if dt <= 0 or len(frames) != steps or n < 2 or n > 8:
        raise ValueError("incomplete or unsupported trace")
    old = [v["position_m"] for v in s["vehicles"]]
    velocities = [[0., 0.] for _ in old]
    previous_modes = ["active"] * n
    thresholds = {"collision": s["collision_m"], "separation": s["separation_m"]}
    stats = {name: {"definite_violation_pair_intervals": 0, "indeterminate_pair_intervals": 0,
                    "curved_only_definite_pair_intervals": 0, "chord_only_pair_intervals": 0,
                    "original_chord_violation_pair_intervals": 0} for name in thresholds}
    durations = {name: [F(0), F(0)] for name in thresholds}
    minimum_lo = minimum_hi = None
    pairs = measured = pruned = 0
    chord_minimum = math.inf
    details = []
    residual = 0.
    for tick, frame in enumerate(frames):
        if not isinstance(frame, dict) or not all(k in frame for k in ("time_s", "positions_m", "velocities_m_s", "modes")):
            raise ValueError("missing trace channel")
        time = cm.number(frame["time_s"])
        if abs(time - (tick + 1) * dt) > F(1, 10 ** 9):
            raise ValueError("nonchronological/nonuniform trace time")
        for name in ("positions_m", "velocities_m_s", "modes"):
            if not isinstance(frame[name], list) or len(frame[name]) != n:
                raise ValueError("missing or mismatched trace channel: " + name)
        now = tick * s["dt_s"]
        wind = [s["wind_m_s"] * math.sin(now / 9), s["wind_m_s"] * math.cos(now / 11)]
        curves = []
        for i in range(n):
            if previous_modes[i] != "active" and frame["modes"][i] == "active":
                raise ValueError("unsupported reactivation after landing")
            curve = cm.motion_curve(old[i], velocities[i], frame["positions_m"][i], frame["velocities_m_s"][i],
                                    s["dt_s"], wind, frame["modes"][i], s["accel_m_s2"])
            residual = max(residual, *(abs(float(p + b + c - end))
                           for p, b, c, end in zip(*curve, cm.vector(frame["positions_m"][i]))))
            curves.append(curve)
        boxes = [cm.curve_bounds(c) for c in curves]
        for i in range(n):
            for j in range(i + 1, n):
                pairs += 1
                chord = swept_distance(old[i], frame["positions_m"][i], old[j], frame["positions_m"][j])
                chord_minimum = min(chord_minimum, chord)
                for name, threshold in thresholds.items():
                    stats[name]["original_chord_violation_pair_intervals"] += int(chord < threshold)
                box_lower = cm.box_lower_squared(boxes[i], boxes[j])
                if (minimum_hi is not None and box_lower >= cm.number(minimum_hi) ** 2
                        and box_lower >= max(cm.number(t) ** 2 for t in thresholds.values())):
                    pruned += 1
                    # The source endpoint closure tolerance is separate from the
                    # exact declared curve. Retain even boundary-scale chord differences.
                    for name, threshold in thresholds.items():
                        stats[name]["chord_only_pair_intervals"] += int(chord < threshold)
                    if any(chord < threshold for threshold in thresholds.values()):
                        details.append({"tick": tick, "vehicles": [s["vehicles"][i]["id"], s["vehicles"][j]["id"]],
                                        "chord_minimum_m": chord, "curve_thresholds_clear_by_exact_aabb": True})
                    continue
                measured += 1
                result = cm.measure_pair(curves[i], curves[j], thresholds, s["dt_s"])
                lo, hi = result["minimum_distance_m_lower"], result["minimum_distance_m_upper"]
                minimum_lo = lo if minimum_lo is None else min(minimum_lo, lo)
                minimum_hi = hi if minimum_hi is None else min(minimum_hi, hi)
                interesting = False
                for name, threshold in thresholds.items():
                    item = result["thresholds"][name]
                    stats[name]["definite_violation_pair_intervals"] += int(item["status"] == "violation")
                    stats[name]["indeterminate_pair_intervals"] += int(item["status"] == "indeterminate")
                    stats[name]["curved_only_definite_pair_intervals"] += int(item["status"] == "violation" and chord >= threshold)
                    stats[name]["chord_only_pair_intervals"] += int(item["status"] == "clear" and chord < threshold)
                    durations[name][0] += cm.number(item["duration_s_lower"])
                    durations[name][1] += cm.number(item["duration_s_upper"])
                    interesting |= item["status"] != "clear" or chord < threshold
                if interesting:
                    details.append({"tick": tick, "vehicles": [s["vehicles"][i]["id"], s["vehicles"][j]["id"]],
                                    "chord_minimum_m": chord, **result})
        old, velocities, previous_modes = frame["positions_m"], frame["velocities_m_s"], frame["modes"]
    for name in thresholds:
        stats[name]["duration_pair_s_lower"] = cm.outward(durations[name][0], -1)
        stats[name]["duration_pair_s_upper"] = cm.outward(durations[name][1], 1)
    return {"frames_checked": len(frames), "vehicle_intervals_checked": len(frames) * n,
            "pair_intervals_checked": pairs, "polynomial_pair_intervals": measured,
            "conservatively_pruned_pair_intervals": pruned,
            "maximum_binary_float_endpoint_residual_m": residual,
            "continuous_minimum_m_lower": minimum_lo, "continuous_minimum_m_upper": minimum_hi,
            "all_pair_chord_minimum_m": chord_minimum, "thresholds": stats, "threshold_details": details}


def execute():
    check_bindings()
    cases, row_map, time_map, configs = load_matrix()
    output = []
    for index, s in enumerate(cases):
        for method in METHODS:
            slot = (s["id"], method)
            try:
                original = row_map[slot]["result"]
                tape = time_map[slot]["planning_seconds"]
                clock = RecordedClock(tape)
                with patch("drone_coordination.simulation.time", SimpleNamespace(perf_counter=clock.perf_counter)):
                    actual, timing = run(s, method, configs[method]["weights"], trace=True)
                if clock.calls != 2 * len(tape):
                    raise ValueError("unused original latency observation")
                compare(tape, timing["planning_seconds"], "latency")
                compare({k: v for k, v in original.items() if k != "frames"},
                        {k: v for k, v in actual.items() if k != "frames"}, "original outcome")
                if original["frames"]:
                    compare(original["frames"], actual["frames"], "original retained trace")
                audit = audit_frames(s, actual["frames"])
                for name, original_name in [("collision", "collision_pair_steps"), ("separation", "separation_pair_steps")]:
                    if audit["thresholds"][name]["original_chord_violation_pair_intervals"] != original[original_name]:
                        raise ValueError("all-pair chord threshold disagrees with original measurement")
                output.append({"scenario_id": slot[0], "arm": method, "map_seed": s["seed"],
                    "fleet": len(s["vehicles"]), "status": "completed_audit",
                    "original_outcome_equivalent": True, "original_retained_frames_compared": len(original["frames"]),
                    "original_latency_samples_consumed": len(tape), "recomputed_trace_sha256": sha_value(actual["frames"]),
                    "original_chord_metrics": {k: original[k] for k in ("min_separation_m", "collision_pair_s", "separation_violation_pair_s")},
                    "audit": audit})
            except Exception as exc:
                output.append({"scenario_id": slot[0], "arm": method, "status": "audit_failure",
                               "error_type": type(exc).__name__, "error": str(exc)})
        print("continuous-motion", (index + 1) * 4, "/96", flush=True)
    example_a = cm.motion_curve([9, 11], [2, -4], [11, 11], [2, 4], 1., [0, 0], "active", 8.)
    example_b = cm.motion_curve([10, 10], [0, 0], [10, 10], [0, 0], 1., [0, 0], "active", 8.)
    example = {"original_chord_minimum_m": swept_distance([9, 11], [11, 11], [10, 10], [10, 10]),
               "analytic_strict_half_m_duration_s": math.sqrt((math.sqrt(2) - 1) / 2),
               "continuous": cm.measure_pair(example_a, example_b, {"collision": .5}, 1.)}
    return {"version": cm.VERSION, "analytic_reproduction": example, "scheduled_slots": 96, "attempted_slots": len(output),
            "completed_slots": sum(r["status"] == "completed_audit" for r in output),
            "failed_slots": sum(r["status"] != "completed_audit" for r in output),
            "new_independent_maps": 0, "original_map_seeds": 12, "fresh_timing_replication": False,
            "original_comparison": "Discrete exact; common.compare float tolerance2e-11*(1+max(abs(a),abs(b)))",
            "physical_validation": False, "rows": output}


def record():
    if (HERE / "results.json.gz").exists() or (HERE / "receipt.json").exists():
        raise ValueError("successor evidence already exists; use replay")
    result = execute()
    write(HERE / "results.json.gz", result)
    write(HERE / "receipt.json", {"version": cm.VERSION, "recorded_at": datetime.now(timezone.utc).isoformat(),
          "python": platform.python_version(), "freeze_sha256": digest(HERE / "freeze.json"),
          "results_sha256": digest(HERE / "results.json.gz"), "scheduled_slots": 96,
          "completed_slots": result["completed_slots"], "failed_slots": result["failed_slots"],
          "proof": "Additional model-conditional pair measurement, full recomputation under unchanged original measured latency input; original outcomes compared, not execution inputs.",
          "fresh_timing_replication": False, "physical_validation": False})
    return {k: v for k, v in result.items() if k != "rows"}


def replay():
    receipt = read(HERE / "receipt.json")
    if (receipt["version"] != cm.VERSION or receipt["freeze_sha256"] != digest(HERE / "freeze.json")
            or receipt["results_sha256"] != digest(HERE / "results.json.gz")):
        raise ValueError("successor receipt/evidence mismatch")
    actual = execute()
    # All successor values and trace digests are deterministic on the replay interpreter.
    if read(HERE / "results.json.gz") != actual:
        raise ValueError("successor replay mismatch")
    return {"status": "PASS", **{k: v for k, v in actual.items() if k != "rows"}}


def summary():
    check_bindings()
    receipt = read(HERE / "receipt.json")
    if receipt["freeze_sha256"] != digest(HERE / "freeze.json") or receipt["results_sha256"] != digest(HERE / "results.json.gz"):
        raise ValueError("successor evidence digest mismatch")
    result = read(HERE / "results.json.gz")
    selected, _, _, _ = load_matrix()
    expected = {(s["id"], method) for s in selected for method in METHODS}
    indexed = unique_index(result["rows"], lambda r: (r["scenario_id"], r["arm"]), "successor outcome")
    if set(indexed) != expected:
        raise ValueError("successor scheduled matrix mismatch")
    complete = [r for r in result["rows"] if r["status"] == "completed_audit"]
    out = {k: v for k, v in result.items() if k != "rows"}
    out["status"] = "PASS" if len(complete) == 96 else "DENIED_INCOMPLETE"
    out["frames_checked"] = sum(r["audit"]["frames_checked"] for r in complete)
    out["vehicle_intervals_checked"] = sum(r["audit"]["vehicle_intervals_checked"] for r in complete)
    for key in ("pair_intervals_checked", "polynomial_pair_intervals", "conservatively_pruned_pair_intervals"):
        out[key] = sum(r["audit"][key] for r in complete)
    out["original_retained_frames_compared"] = sum(r["original_retained_frames_compared"] for r in complete)
    out["original_latency_samples_consumed"] = sum(r["original_latency_samples_consumed"] for r in complete)
    out["maximum_endpoint_closure_residual_m"] = max((r["audit"]["maximum_binary_float_endpoint_residual_m"] for r in complete), default=None)
    out["thresholds"] = {}
    for name in ("collision", "separation"):
        rows = [r["audit"]["thresholds"][name] for r in complete]
        out["thresholds"][name] = {key: sum(r[key] for r in rows) for key in rows[0] if not key.startswith("duration_")} if rows else {}
        if rows:
            out["thresholds"][name].update({
                "duration_pair_s_lower": cm.outward(sum((cm.number(r["duration_pair_s_lower"]) for r in rows), F(0)), -1),
                "duration_pair_s_upper": cm.outward(sum((cm.number(r["duration_pair_s_upper"]) for r in rows), F(0)), 1)})
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("freeze", "run", "replay", "check-bindings", "summary"))
    args = parser.parse_args()
    action = {"freeze": freeze, "run": record, "replay": replay, "check-bindings": check_bindings, "summary": summary}[args.command]
    print(action())
