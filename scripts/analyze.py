"""Whole-map paired bootstrap; keep every scheduled case and undefined ratios."""
import argparse
from collections import defaultdict
import math
import random
import statistics
from common import ROOT, read, write, compare

METRICS = ("completion_fraction", "coverage_fraction", "energy_wh", "energy_per_completed_task_wh",
           "makespan_s", "deadline_misses", "collision_pair_steps", "separation_violation_pair_s",
           "obstacle_steps", "geofence_steps", "communication_bytes", "fallback_steps", "aborted",
           "max_planning_s", "p95_planning_s")


def interval(values, confidence=.95, draws=2000):
    if not values: return None
    rng = random.Random(911)
    n = len(values)
    samples = sorted(statistics.mean(rng.choices(values, k=n)) for _ in range(draws))
    alpha = (1 - confidence) / 2
    return {"estimate": statistics.mean(values), "lower": samples[int(alpha * draws)],
            "upper": samples[min(draws - 1, int((1 - alpha) * draws))],
            "confidence": confidence, "independent_maps": n, "bootstrap_draws": draws}


def analyze(stage):
    rows = read(ROOT / "results" / stage / "runs.json.gz")
    timing = read(ROOT / "results" / stage / "timings.json")
    times = {(r["scenario_id"], r["arm"]): r for r in timing["rows"]}
    grouped, successful = defaultdict(list), {}
    for row in rows:
        if row["status"] == "completed_execution":
            r = dict(row["result"])
            r.update({k: times[r["scenario_id"], row["arm"]][k] for k in ("max_planning_s", "p95_planning_s")})
            grouped[r["dynamics"], r["fleet"], row["arm"]].append(r)
            successful[r["scenario_id"], row["arm"]] = r
    table = []
    for (dynamics, fleet, arm), group in sorted(grouped.items()):
        metrics = {}
        for metric in METRICS:
            by_map = defaultdict(list)
            for r in group:
                if r[metric] is not None: by_map[r["seed"]].append(float(r[metric]))
            metrics[metric] = {"interval": interval([statistics.mean(v) for v in by_map.values()]),
                               "undefined_episodes": sum(r[metric] is None for r in group)}
        collision_maps = len({r["seed"] for r in group if r["collision_pair_steps"]})
        total_maps = len({r["seed"] for r in group})
        table.append({"dynamics": dynamics, "fleet": fleet, "arm": arm, "episodes": len(group), "metrics": metrics,
                      "censored_makespans": sum(r["makespan_censored"] for r in group),
                      "collision_maps": collision_maps,
                      "zero_failure_exact_one_sided_95_upper": 1 - .05 ** (1 / total_maps) if collision_maps == 0 else None})
    effects = []
    for arm, base in [("decentralized", "auction"), ("learned", "auction"),
                      ("learned-no-memory", "learned"), ("learned-no-filter", "learned"),
                      ("learned-no-reciprocal", "learned"), ("learned-no-comm-fault", "learned")]:
        for dynamics in ("kinematic", "acceleration"):
            for metric in METRICS:
                by_map = defaultdict(list)
                eligible = missing = 0
                for (sid, a), r in successful.items():
                    if a != arm or r["dynamics"] != dynamics: continue
                    eligible += 1
                    b = successful.get((sid, base))
                    if b is None or r[metric] is None or b[metric] is None:
                        missing += 1
                    else: by_map[r["seed"]].append(float(r[metric]) - float(b[metric]))
                if eligible:
                    effects.append({"arm_minus_base": arm + " - " + base, "dynamics": dynamics, "metric": metric,
                                    "eligible_episodes": eligible, "missing_pairs": missing,
                                    "interval": interval([statistics.mean(v) for v in by_map.values()], .975)})
    # Two predeclared primary comparisons. H1 concerns host compute, not network parallelism.
    h1, h2 = {}, {}
    for seed in sorted({r["seed"] for r in successful.values()}):
        matched = { (r["fleet"], a): r for (sid, a), r in successful.items() if r["seed"] == seed and r["dynamics"] == "kinematic" }
        if all((n, a) in matched for n in (4, 256) for a in ("auction", "decentralized")):
            h1[seed] = ((matched[256, "decentralized"]["max_planning_s"] - matched[4, "decentralized"]["max_planning_s"])
                        - (matched[256, "auction"]["max_planning_s"] - matched[4, "auction"]["max_planning_s"]))
        vals = [matched[n, "learned"]["completion_fraction"] - matched[n, "auction"]["completion_fraction"]
                for n in (64, 256) if (n, "learned") in matched and (n, "auction") in matched]
        if vals: h2[seed] = statistics.mean(vals)
    generalization = []
    for subset, pred in [("seen-sizes", lambda r: r["fleet"] in (4,16)),
                         ("unseen-sizes", lambda r: r["fleet"] in (64,256)),
                         ("heldout-communications", lambda r: r["profile"] % 4 in (2,3)),
                         ("heldout-corridor-family", lambda r: r["family"] == "corridor")]:
        pairs = defaultdict(list)
        for (sid, arm), r in successful.items():
            if arm == "learned" and r["dynamics"] == "kinematic" and pred(r) and (sid,"auction") in successful:
                pairs[r["seed"]].append(r["completion_fraction"] - successful[sid,"auction"]["completion_fraction"])
        generalization.append({"subset": subset, "learned_minus_auction_completion": interval([statistics.mean(v) for v in pairs.values()], .975)})
    return {"stage": stage, "scheduled": len(rows), "attempted": len(rows), "unattempted": 0,
            "execution_failures": sum(r["status"] != "completed_execution" for r in rows),
            "table": table, "paired_effects": effects,
            "H1_decentralized_minus_auction_latency_growth_s": interval(list(h1.values()), .975),
            "H2_learned_minus_auction_heldout_size_completion": interval(list(h2.values()), .975),
            "generalization": generalization,
            "independence": "Whole seed/map bootstrap; fleet variants nested. Synthetic conditional intervals only.",
            "multiplicity": "Two primary 97.5% intervals (Bonferroni); all other contrasts descriptive.",
            "missing_policy": "Zero-completion energy ratios undefined and counted. Execution failures retained in scheduled denominator; conditional means explicitly diagnostic.",
            "timing_host": {k: timing[k] for k in ("host", "processor", "python", "elapsed_s")}}


def svg(data):
    points = [r for r in data["table"] if r["dynamics"] == "kinematic" and r["arm"] in ("greedy","auction","decentralized","learned")]
    colors = {"greedy":"#555", "auction":"#1673b1", "decentralized":"#a53e00", "learned":"#24813b"}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="410" viewBox="0 0 760 410">',
             '<rect width="760" height="410" fill="white"/><text x="40" y="25" font-family="sans-serif">Synthetic completion and observed collision risk; 95% map bootstrap</text>']
    for panel, metric in enumerate(("completion_fraction", "collision_pair_steps")):
        x0 = 50 + panel * 370
        ymax = 1 if panel == 0 else max(1, max(r["metrics"][metric]["interval"]["upper"] for r in points))
        parts.append(f'<path d="M{x0} 60 V330 H{x0+300}" fill="none" stroke="black"/>')
        parts.append(f'<text x="{x0}" y="50" font-family="sans-serif">{metric} (max {ymax:.2g})</text>')
        for arm, color in colors.items():
            coords=[]
            for r in points:
                if r["arm"] != arm: continue
                x = x0 + 20 + (4,16,64,256).index(r["fleet"]) * 85
                v = r["metrics"][metric]["interval"]
                y = 330 - v["estimate"] / ymax * 250
                coords.append(f"{x},{y}")
                parts.append(f'<path d="M{x} {330-v["lower"]/ymax*250} V{330-v["upper"]/ymax*250}" stroke="{color}"/><circle cx="{x}" cy="{y}" r="3" fill="{color}"/>')
            parts.append(f'<polyline points="{" ".join(coords)}" fill="none" stroke="{color}"/>')
        for i,n in enumerate((4,16,64,256)):
            parts.append(f'<text x="{x0+15+i*85}" y="350" font-family="sans-serif">{n}</text>')
    for i,(arm,color) in enumerate(colors.items()):
        parts.append(f'<text x="{50+i*180}" y="390" fill="{color}" font-family="sans-serif">{arm}</text>')
    return "\n".join(parts)+"\n</svg>\n"


if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("stage"); p.add_argument("--check",action="store_true"); a=p.parse_args()
    data=analyze(a.stage); target=ROOT/"reports"/a.stage
    if a.check:
        compare(read(target/"analysis.json"), data)
        assert (target/"risk-completion.svg").read_text() == svg(data)
        print("PASS analysis", a.stage)
    else:
        write(target/"analysis.json",data)
        (target/"risk-completion.svg").write_text(svg(data))
        print("analyzed",a.stage, data["scheduled"],"scheduled slots")
