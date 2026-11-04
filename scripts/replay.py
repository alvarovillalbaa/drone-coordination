"""v2 trace replay: recompute all decisions with the frozen measured clock input.

Host performance measurements cannot be regenerated from a simulation seed.
Never replace the original latency observations or call this fresh timing proof.
"""
import argparse
import math
from types import SimpleNamespace
from unittest.mock import patch
from drone_coordination.allocation import METHODS
from drone_coordination.simulation import run
from common import ROOT,read,compare,digest,write
from study import bindings


class RecordedClock:
    def __init__(self, values):
        if any(not math.isfinite(v) or v<0 for v in values):raise ValueError("invalid latency tape")
        self.values=values
        self.calls=0

    def perf_counter(self):
        index=self.calls//2
        if index>=len(self.values):raise ValueError("latency tape exhausted")
        value=0. if self.calls%2==0 else self.values[index]
        self.calls+=1
        return value


def replay(stage):
    replay_protocol=read(ROOT/"experiments/replay-v2.json")
    for name,sha in replay_protocol["source_bindings"].items():
        if digest(ROOT/name)!=sha:raise ValueError("replay implementation digest mismatch: "+name)
    target=bindings(stage)
    output=ROOT/"results"/stage
    receipt=read(output/"receipt.json")
    if digest(output/"timings.json")!=receipt["timings_sha256"]:raise ValueError("latency digest mismatch")
    if digest(output/"runs.json.gz")!=receipt["runs_sha256"]:raise ValueError("outcome digest mismatch")
    rows=read(output/"runs.json.gz")
    timings=read(output/"timings.json")
    cases={s["id"]:s for s in read(target/"cases.json.gz")}
    configs=read(target/"allocators.json")
    time_map={(r["scenario_id"],r["arm"]):r for r in timings["rows"]}
    if len(time_map)!=len(rows):raise ValueError("missing/duplicate timing records")
    ablations={"learned-no-memory":{"memory":False},"learned-no-filter":{"local_filter":False},
               "learned-no-reciprocal":{"reciprocal":False},"learned-no-comm-fault":{"communication":False}}
    checked=0
    for index,row in enumerate(rows):
        if row["status"]!="completed_execution":raise ValueError("cannot recompute a crashed simulator as valid")
        expected=row["result"];arm=row["arm"];sid=expected["scenario_id"]
        method=arm if arm in METHODS else "learned"
        tape=time_map[sid,arm]["planning_seconds"]
        clock=RecordedClock(tape)
        # Replace only the simulation module's clock reference, never global time.
        # This is an explicit exogenous replay input, not a bypass of a live deadline.
        with patch("drone_coordination.simulation.time",SimpleNamespace(perf_counter=clock.perf_counter)):
            actual,timing=run(cases[sid],method,configs[method]["weights"],trace=bool(expected["frames"]),**ablations.get(arm,{}))
        if clock.calls!=2*len(tape):raise ValueError("unused latency observations")
        compare(expected,actual,f"{stage}[{index}]")
        compare(tape,timing["planning_seconds"],f"clock[{index}]")
        checked+=1
        if index%96==0:print(stage,"verified",index+1,"/",len(rows),flush=True)
    return {"status":"PASS","protocol":"ae04-replay-v2","stage":stage,"scheduled_slots_recomputed":checked,
            "source_binding":"original freeze.json validated","latency_input_sha256":digest(output/"timings.json"),
            "outcome_sha256":digest(output/"runs.json.gz"),"numeric_comparison":"Discrete exact; 2e-11 absolute + relative floats",
            "proof":"All assignments, trajectories, events and metrics recomputed under the original measured latency input; no outcome copy-through.",
            "fresh_timing_replication":False}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage");p.add_argument("--save",action="store_true");a=p.parse_args()
    result=replay(a.stage)
    if a.save:write(ROOT/"docs"/(a.stage+"-replay-v2.json"),result)
    print(result)
