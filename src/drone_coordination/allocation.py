"""Greedy, one-round centralized auction, sector-local allocation and learned bids."""
import math
from .geometry import distance, route

METHODS = ("greedy", "auction", "decentralized", "learned")


def features(v, task, s, now):
    travel = distance(v["position_m"], task["position_m"]) / s["speed_m_s"]
    slack = task["deadline_s"] - now - travel - task["service_s"]
    return [travel / 30, -task["priority"] / 3, -1 / max(1, slack), 1 - v["soc"]]


def allocate(method, states, tasks, s, now, version, weights=None, memory=None):
    if method not in METHODS:
        raise ValueError("unknown allocator")
    weights = weights or [1., 1., 1., 1.]
    available = [t for t in tasks if not t.get("completed") and t["arrival_s"] <= now <= t["deadline_s"]]
    vehicles = [v for v in states if v["mode"] == "active" and v["soc"] > .15]
    assignments, used, operations, bytes_sent = {}, set(), 0, 0
    def bid(v, t):
        nonlocal operations
        operations += 1
        if t["payload"] not in v["payloads"]:
            return math.inf
        if method == "learned":
            score = sum(a * b for a, b in zip(weights, features(v, t, s, now)))
            if memory and memory.get(v["id"]) == t["id"]:
                score -= .15
            return score
        return distance(v["position_m"], t["position_m"]) / t["priority"] ** weights[0]
    def assign(v, t):
        path = route(v["position_m"], t["position_m"], s)
        if path is None:
            return False
        length, previous = 0., v["position_m"]
        for p in path:
            length += distance(previous, p)
            previous = p
        duration = length / s["speed_m_s"] + t["service_s"]
        energy = duration * (s["hover_w"] + s["move_w_per_m_s2"] * s["speed_m_s"] ** 2) / 3600
        if now + duration > t["deadline_s"] or energy > (v["soc"] - .1) * s["capacity_wh"]:
            return False
        assignments[v["id"]] = {"task_id": t["id"], "waypoints_m": path, "expected_wh": energy}
        used.add(t["id"])
        return True
    if method in ("auction", "learned"):
        # Every feasible agent-task bid is exposed to a deterministic one-round auction.
        edges = sorted((bid(v, t), v["id"], t["id"]) for v in vehicles for t in available)
        vm, tm = {v["id"]: v for v in vehicles}, {t["id"]: t for t in available}
        bytes_sent = 64 * len(vehicles) + 24 * len(edges)
        for cost, vid, tid in edges:
            if math.isfinite(cost) and vid not in assignments and tid not in used:
                assign(vm[vid], tm[tid])
    else:
        # Decentralized nodes share claims only inside static x-axis sectors.
        sectors = min(4, len(vehicles))
        def sector(p):
            return min(sectors - 1, int(p[0] / s["size_m"] * sectors))
        for v in vehicles:
            pool = [t for t in available if t["id"] not in used and
                    (method != "decentralized" or sector(t["position_m"]) == sector(v["position_m"]))]
            for t in sorted(pool, key=lambda t: (bid(v, t), t["id"])):
                if t["payload"] in v["payloads"] and assign(v, t):
                    break
        bytes_sent = (32 * len(vehicles) + 32 * len(assignments)) if method == "decentralized" else 64 * len(vehicles) + 32 * len(assignments)
    return {"schema": "ae04-plan-v1", "frame": s["frame"], "version": version,
            "cutoff_s": now, "expires_s": now + 12., "assignments": assignments,
            "resource_wh": sum(x["expected_wh"] for x in assignments.values()),
            "operations": operations, "communication_bytes": bytes_sent,
            "configuration": {"method": method, "weights": weights,
                              "tools": [], "provider": None, "retries": 0}}
