"""Equal configuration opportunities; empirical policy selection on train only."""
import itertools
import platform
from drone_coordination.allocation import METHODS
from drone_coordination.scenarios import scenario
from drone_coordination.simulation import run
from common import ROOT, write, digest, scientific_files


def train():
    out = ROOT / "experiments/training"
    if out.exists(): raise ValueError("training is immutable; use a new version")
    cases = [scenario(seed, n, seed % 2, "training-open" if seed % 2 else "training-blocks")
             for seed in range(20, 24) for n in (4, 16)]
    write(out / "cases.json", cases)
    for method in METHODS:
        candidates = ([[p, 0., 0., 0.] for p in (0., .25, .5, .75, 1., 1.5, 2., 3.)]
                      if method != "learned" else [[1., p, u, b] for p, u, b in itertools.product((.25, 1.), (0., 2.), (0., 1.))])
        ledger = []
        for weights in candidates:
            outcomes = []
            for s in cases:
                r, timing = run(s, method, weights)
                score = r["completion_fraction"] - .01 * r["energy_wh"] / r["scheduled_tasks"] - 2 * bool(r["collision_pair_steps"])
                outcomes.append({"scenario_id": s["id"], "score": score, "completion": r["completion_fraction"],
                                 "collision_pair_steps": r["collision_pair_steps"], "max_planning_s": timing["max_planning_s"]})
            ledger.append({"weights": weights, "score": sum(x["score"] for x in outcomes) / len(outcomes), "outcomes": outcomes})
        chosen = max(range(len(ledger)), key=lambda i: (ledger[i]["score"], -i))
        write(out / (method + ".json"), {"schema": "ae04-allocator-card-v1", "method": method,
              "weights": candidates[chosen], "selected_index": chosen, "candidate_count": 8,
              "selection": "Maximum training objective, ties earliest candidate; no test data.",
              "training_cases_sha256": digest(out / "cases.json"), "ledger": ledger,
              "information": "Only arrived tasks and noisy current state; memory is previous assignments.",
              "limitations": "Empirically selected tiny linear policy; no real-world training, LLM or learned dynamics."})
        print(method, "selected", chosen, "training score", ledger[chosen]["score"], flush=True)
    write(out / "provenance.json", {"host": platform.platform(), "python": platform.python_version(),
          "code": {str(p.relative_to(ROOT)): digest(p) for p in scientific_files()}, "scheduled_runs": 256,
          "train_seeds": list(range(20, 24)), "train_fleets": [4, 16], "train_profiles": [0, 1]})


if __name__ == "__main__": train()
