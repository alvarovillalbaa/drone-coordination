"""FND-01 file interchange, preserving scheduled and independent-unit counts."""
from copy import deepcopy
from datetime import datetime, timezone
import statistics
from common import ROOT, read, write, digest

LIMITS=["Authored synthetic scenarios and uncalibrated vehicle/communication coefficients.",
        "Kinematic scaling and acceleration dynamics are separate; no measured flight validation.",
        "No LLM, operational safety, certification or product qualification claim."]


def export():
    stage="main-v1"; out=ROOT/"results/contracts"; freeze=read(ROOT/"experiments"/stage/"freeze.json")
    protocol=read(ROOT/"experiments"/stage/"protocol.json")
    cases=read(ROOT/"experiments"/stage/"cases.json.gz")
    rows=read(ROOT/"results"/stage/"runs.json.gz")
    def ref(id,path,scope="payload"):
        return {"artifact_id":id,"locator":path,"sha256":digest(ROOT/path),"hash_scope":scope}
    provenance={"created_at":freeze["frozen_at"],"producer_revision":freeze["code_revision"],
                "source_refs":["docs/sources/AE-04-drone-coordination.md","experiments/main-v1/freeze.json"],"parent_artifact_ids":[]}
    for name,path,evidence in [("scenarios","experiments/main-v1/cases.json.gz","synthetic_fixture"),
                               ("analysis","reports/main-v1/analysis.json","simulated"),
                               ("traces","results/main-v1/runs.json.gz","simulated")]:
        write(out/(name+".artifact.json"),{"schema_version":"0.1.0","artifact_id":"ae04-"+name,"project_id":"AE-04",
              "artifact_type":"civilian-fleet-"+name,"producer_version":"0.1.0","payload_path":path,
              "payload_sha256":digest(ROOT/path),"payload_schema":"urn:ae04:"+name+":v1","evidence_class":evidence,
              "units":{"position":"m ENU","time":"s","energy":"Wh","communication":"byte"},"provenance":provenance,"limitations":LIMITS})
    dataset={"schema_version":"0.1.0","dataset_id":"ae04-synthetic-layouts-v1","project_id":"AE-04",
             "payload":ref("ae04-scenarios","experiments/main-v1/cases.json.gz"),"source_url":"urn:ae04:authored:scenarios:v1",
             "source_version":"1","accessed_on":"2026-11-04","evidence_class":"synthetic_fixture",
             "rights":{"status":"permission_confirmed","basis":"Authored fixtures for user-authorized private research",
                       "allowed_uses":["private research","offline reproduction"],"redistribution":"requires_review"},
             "sensitivity":"synthetic_only","row_count":len(cases),"parent_dataset_ids":[],"limitations":LIMITS,
             "splits":[{"name":"heldout-synthetic","record_ids":[s["id"] for s in cases]}],
             "split_policy":{"grouping_key":"seeded map layout; fleet and fidelity variants nested",
                             "time_policy":"Mission-relative seconds; all future task arrivals hidden from allocators",
                             "deduplication_policy":"Disjoint training/pilot/main seeds; complete geometry families and sizes held out as declared",
                             "holdout_access_policy":protocol["splits"]}}
    write(out/"dataset.json",dataset)
    arms=sorted({r["arm"] for r in rows})
    experiment={"schema_version":"0.1.0","experiment_id":"ae04-main-v1","project_id":"AE-04","study_stage":"confirmatory",
                "protocol_id":"ae04-main-v1","protocol_sha256":digest(ROOT/"experiments/main-v1/protocol.json"),
                "code_revision":freeze["code_revision"],"dependency_lock_sha256":digest(ROOT/"environment.json"),
                "input_artifacts":[ref("ae04-scenarios","experiments/main-v1/cases.json.gz")],
                "input_manifests":[ref("ae04-scenarios-manifest","results/contracts/scenarios.artifact.json","manifest"),
                                   ref("ae04-dataset-manifest","results/contracts/dataset.json","manifest")],
                "arms":[{"arm_id":a,"kind":"model" if a.startswith("learned") else "classical",
                         "configuration_ref":"experiments/main-v1/allocators.json","configuration_sha256":digest(ROOT/"experiments/main-v1/allocators.json"),
                         "budget":{"max_wall_time_ms":2000,"max_input_tokens":0,"max_output_tokens":0,"max_model_calls":0,"max_tool_calls":0,
                                   "max_spend":{"amount":0,"currency":"EUR"}}} for a in arms],
                "scenario_ids":[s["id"] for s in cases],"seed_policy":"Frozen synthetic recipes; no random policy responses; whole-seed bootstrap.",
                "repetitions_per_scenario":1,"independent_unit":protocol["independent_unit"],"split_policy":protocol["splits"],
                "metrics":[{"metric_id":"task-completion","definition":"Completed tasks divided by all scheduled tasks, with episode means per map.",
                            "unit":"fraction","direction":"maximize","denominator":"All scheduled episodes; failures retained; zero completion counted.",
                            "aggregation":"Equal-weight per-map means over fleet/fidelity variants; diagnostics separated in analysis."}],
                "primary_metric_id":"task-completion","failure_policy":protocol["stopping"],"analysis_plan":protocol["analysis"],
                "stopping_rule":protocol["stopping"],"limitations":LIMITS}
    write(out/"experiment.json",experiment)
    results=[]
    for arm in arms:
        selected=[r for r in rows if r["arm"]==arm]
        valid=[r["result"] for r in selected if r["status"]=="completed_execution"]
        failed=len(selected)-len(valid)
        # FND simple result is suppressed on any execution failure. Domain mission failures
        # (misses, aborts, collision) are valid observations and retain their zero/low scores.
        estimate={"status":"reported" if not failed else "not_estimated","value":None,"unit":"fraction",
                  "method":"All scheduled equal-weight map means; detailed per-fidelity uncertainty in analysis."}
        if not failed:
            maps={seed:statistics.mean(r["completion_fraction"] for r in valid if r["seed"]==seed) for seed in {r["seed"] for r in valid}}
            estimate["value"]=statistics.mean(maps.values())
        result={"schema_version":"0.1.0","result_id":"ae04-"+arm,"project_id":"AE-04","experiment_id":"ae04-main-v1",
                "arm_id":arm,"metric_id":"task-completion","evidence_class":"simulated","scheduled_count":len(selected),
                "unattempted_count":0,"unattempted_reasons":[],"attempted_count":len(selected),"valid_count":len(valid),"failed_count":failed,
                "independent_unit_count":len({r["seed"] for r in valid}),"estimate":estimate,
                "failures":[{"type":"simulator_failure","count":failed}] if failed else [],
                "analysis_artifact":ref("ae04-analysis","reports/main-v1/analysis.json"),"limitations":LIMITS}
        write(out/(arm+".result.json"),result); results.append(result)
    bindings={"protocol":{"locator":"experiments/main-v1/protocol.json","sha256":digest(ROOT/"experiments/main-v1/protocol.json")},
              "dependency_lock":{"locator":"environment.json","sha256":digest(ROOT/"environment.json")}}
    write(out/"bundle.json",{"dataset":dataset,"experiment":experiment,"result":results[0],"bindings":bindings})


if __name__=="__main__":export()
