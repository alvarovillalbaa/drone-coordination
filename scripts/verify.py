"""Independent representative Decimal dynamics/energy and ledger checks."""
import argparse
from decimal import Decimal as D
import math
from drone_coordination.simulation import run
from drone_coordination.scenarios import scenario
from common import ROOT, read, write, digest
from study import bindings


def verify(stage):
    target = bindings(stage)
    scenarios = {s["id"]: s for s in read(target/"cases.json.gz")}
    rows = read(ROOT/"results"/stage/"runs.json.gz")
    receipt = read(ROOT/"results"/stage/"receipt.json")
    assert digest(ROOT/"results"/stage/"runs.json.gz") == receipt["runs_sha256"]
    assert digest(ROOT/"results"/stage/"timings.json") == receipt["timings_sha256"]
    assert receipt["scheduled"] == len(rows) == receipt["attempted"] + receipt["unattempted"]
    frames_checked=0; intervals_checked=0; max_energy_residual=0.; max_dynamics_residual=0.
    for row in rows:
        if row["status"] != "completed_execution": continue
        r=row["result"]; s=scenarios[r["scenario_id"]]
        assert r["completed_tasks"]+r["deadline_misses"] == len(s["tasks"])
        assert len(set(r["completed_task_ids"])) == r["completed_tasks"]
        assert r["accepted_plans"] == sum(e["status"] == "accept" for e in r["events"])
        assert r["rejected_plans"] == sum(e["status"] == "reject" for e in r["events"])
        for e in r["events"]:
            if e["status"]=="accept": assert e["checks"] and not e["reasons"]
        assert abs(sum(v["energy_wh"] for v in r["final_states"])-r["energy_wh"])<1e-9
        previous=[v["position_m"] for v in s["vehicles"]]
        velocities=[[0.,0.] for _ in previous]
        energies=[D(0) for _ in previous]
        modes=["active"] * len(previous)
        for frame in r["frames"]:
            dt=D(str(s["dt_s"])); now=frame["time_s"]-s["dt_s"]
            wind=[s["wind_m_s"]*math.sin(now/9),s["wind_m_s"]*math.cos(now/11)]
            for i,v in enumerate(frame["velocities_m_s"]):
                active=frame["modes"][i]=="active"
                if active:
                    step=(D(str(s["hover_w"]))+D(str(s["move_w_per_m_s2"]))*sum(D(str(x))**2 for x in v))*dt/D(3600)
                    energies[i]+=step
                    for k in (0,1):
                        ground_v=(D(str(v[k]))+D(str(velocities[i][k])))/2 if s["dynamics"]=="acceleration" else D(str(v[k]))
                        expected=D(str(previous[i][k]))+(ground_v+D(str(wind[k])))*dt
                        residual=abs(float(expected)-frame["positions_m"][i][k])
                        max_dynamics_residual=max(max_dynamics_residual,residual)
                        assert residual<1e-9
                    if s["dynamics"]=="acceleration":
                        assert math.hypot(*(v[k]-velocities[i][k] for k in (0,1)))<=s["accel_m_s2"]*float(dt)+1e-9
                residual=abs(float(energies[i])-frame["energy_wh"][i])
                max_energy_residual=max(max_energy_residual,residual)
                assert residual<1e-9
                intervals_checked+=1
            previous=frame["positions_m"]; velocities=frame["velocities_m_s"]; modes=frame["modes"]
            frames_checked+=1
    # Refinement is discrepancy evidence, not a gate granting physical credibility.
    refinement=[]
    for n in (2,8):
        for method in ("greedy","auction","decentralized","learned"):
            vals=[]
            for dt in (1.,.5,.25):
                s=scenario(8000,n,1,"blocks","acceleration"); s["dt_s"]=dt
                r,_=run(s,method,read(ROOT/"experiments/training"/(method+".json"))["weights"])
                vals.append({"dt_s":dt,"completion":r["completion_fraction"],"energy_wh":r["energy_wh"],"collisions":r["collision_pair_steps"]})
            refinement.append({"fleet":n,"method":method,"resolutions":vals,
                               "energy_relative_1s_vs_quarter":abs(vals[0]["energy_wh"]-vals[-1]["energy_wh"])/max(vals[-1]["energy_wh"],1e-9)})
    return {"stage":stage,"scheduled_slots_checked":len(rows),"frames_checked":frames_checked,
            "vehicle_intervals_checked":intervals_checked,"max_decimal_energy_absolute_residual_wh":max_energy_residual,
            "max_decimal_dynamics_absolute_residual_m":max_dynamics_residual,"refinement":refinement,
            "physical_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",nargs="?",default="main-v1");p.add_argument("--save",action="store_true");a=p.parse_args()
    result=verify(a.stage)
    if a.save:write(ROOT/"reports"/a.stage/"verification.json",result)
    print(result)
