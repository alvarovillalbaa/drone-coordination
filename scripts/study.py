"""Immutable pilot/main protocols, fully scheduled failure ledger and replay."""
import argparse
from datetime import datetime, timezone
import platform
import subprocess
import time
from drone_coordination.allocation import METHODS
from drone_coordination.scenarios import scenario
from drone_coordination.simulation import run
from common import ROOT, read, write, digest, scientific_files, compare


def freeze(stage, protocol):
    target = ROOT / "experiments" / stage
    if target.exists(): raise ValueError("immutable stage already exists")
    cases = []
    if stage.startswith("pilot"):
        seeds, fleets = range(100, 103), (4, 16, 64, 256)
    else:
        seeds, fleets = protocol["map_seeds"], (4, 16, 64, 256)
    for seed in seeds:
        family = ("open", "blocks", "corridor")[seed % 3]
        profile = seed % 8
        for n in fleets:
            cases.append(scenario(seed, n, profile, family))
        if not stage.startswith("pilot"):
            for n in (2, 8):
                cases.append(scenario(seed, n, profile, family, "acceleration"))
    write(target / "protocol.json", protocol)
    write(target / "cases.json.gz", cases)
    configs = {method: read(ROOT / "experiments/training" / (method + ".json")) for method in METHODS}
    write(target / "allocators.json", configs)
    write(target / "freeze.json", {"frozen_at": datetime.now(timezone.utc).isoformat(),
          "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
          "code": {str(p.relative_to(ROOT)): digest(p) for p in scientific_files()},
          "inputs": {p.name: digest(p) for p in [target / "protocol.json", target / "cases.json.gz", target / "allocators.json"]}})
    print("frozen", stage, len(cases), "scenarios")


def bindings(stage):
    target = ROOT / "experiments" / stage
    frozen = read(target / "freeze.json")
    for name, sha in frozen["code"].items():
        if digest(ROOT / name) != sha: raise ValueError("frozen code changed: " + name)
    for name, sha in frozen["inputs"].items():
        if digest(target / name) != sha: raise ValueError("frozen input changed: " + name)
    return target


def execute(stage, replay=False):
    target = bindings(stage)
    output = ROOT / "results" / stage
    if output.exists() and not replay: raise ValueError("immutable results already exist")
    cases, configs, protocol = read(target / "cases.json.gz"), read(target / "allocators.json"), read(target / "protocol.json")
    rows, timings, start = [], [], time.perf_counter()
    for index, s in enumerate(cases):
        arms = [(m, m, {}) for m in METHODS]
        if s["dynamics"] == "kinematic" and protocol.get("ablations"):
            arms += [("learned-no-memory", "learned", {"memory": False}),
                     ("learned-no-filter", "learned", {"local_filter": False}),
                     ("learned-no-reciprocal", "learned", {"reciprocal": False}),
                     ("learned-no-comm-fault", "learned", {"communication": False})]
        for arm, method, options in arms:
            try:
                # Full trajectories for one example per fidelity/arm. All other runs retain
                # proposals, validation events, final states and aggregate step measurements.
                full_trace = index < 6
                r, timing = run(s, method, configs[method]["weights"], trace=full_trace, **options)
                row = {"arm": arm, "status": "completed_execution", "result": r}
            except Exception as exc:
                row = {"arm": arm, "status": "simulator_failure", "scenario_id": s["id"],
                       "error_type": type(exc).__name__, "error": str(exc)}
                timing = {}
            rows.append(row)
            timings.append({"scenario_id": s["id"], "arm": arm, **timing})
        if index % 12 == 0:
            print(stage, index + 1, "/", len(cases), "elapsed", round(time.perf_counter() - start, 2), flush=True)
    if replay:
        compare(read(output / "runs.json.gz"), rows)
        print("PASS replay", stage, len(rows), "scheduled slots")
    else:
        write(output / "runs.json.gz", rows)
        write(output / "timings.json", {"python": platform.python_version(), "host": platform.platform(),
              "processor": platform.processor(), "elapsed_s": time.perf_counter() - start, "rows": timings})
        write(output / "receipt.json", {"stage": stage, "finished_at": datetime.now(timezone.utc).isoformat(),
              "freeze_sha256": digest(target / "freeze.json"), "scheduled": len(rows), "attempted": len(rows),
              "failed": sum(r["status"] != "completed_execution" for r in rows), "unattempted": 0,
              "runs_sha256": digest(output / "runs.json.gz"), "timings_sha256": digest(output / "timings.json")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("freeze", "run", "replay")); parser.add_argument("stage")
    parser.add_argument("--protocol")
    args = parser.parse_args()
    if args.command == "freeze": freeze(args.stage, read(args.protocol))
    else: execute(args.stage, args.command == "replay")
