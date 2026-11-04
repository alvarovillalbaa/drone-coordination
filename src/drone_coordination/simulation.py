"""Point/acceleration simulator, local reciprocal avoidance, constraint events."""
from copy import deepcopy
import math
import random
import time
from .allocation import allocate
from .contracts import validate_scenario, validate_plan
from .geometry import clear, distance, swept_distance, nearby_pairs


def limited(vector, limit):
    length = math.hypot(*vector)
    return [x * min(1., limit / length) for x in vector] if length else [0., 0.]


def integrate(p, v, desired, s, wind=(0, 0)):
    dt = s["dt_s"]
    if s["dynamics"] == "acceleration":
        change = limited([desired[k] - v[k] for k in range(2)], s["accel_m_s2"] * dt)
        nv = [v[k] + change[k] for k in range(2)]
        # Constant acceleration over the interval; wind is a ground-velocity discrepancy.
        np = [p[k] + (v[k] + nv[k]) * dt / 2 + wind[k] * dt for k in range(2)]
    else:
        nv = list(desired)
        np = [p[k] + (nv[k] + wind[k]) * dt for k in range(2)]
    return np, nv


def run(scenario, method="greedy", weights=None, *, local_filter=True,
        reciprocal=True, memory=True, communication=True, trace=False):
    s = validate_scenario(deepcopy(scenario))
    states, tasks = s["vehicles"], s["tasks"]
    for v in states:
        v.update(velocity_m_s=[0., 0.], mode="active", energy_wh=0., covariance_m2=s["localization_sigma_m"] ** 2)
    task_map = {t["id"]: t for t in tasks}
    dt, events, frames, latencies = s["dt_s"], [], [], []
    pending, active, assignment_version, proposal_version = [], None, 0, 0
    service, history, fallback_reasons = {}, {}, {}
    totals = {"communication_bytes": 0, "bid_operations": 0, "accepted_plans": 0, "rejected_plans": 0,
              "dropped_plans": 0, "planning_timeouts": 0, "local_rejections": 0, "fallback_steps": 0,
              "collision_pair_steps": 0, "separation_pair_steps": 0, "obstacle_steps": 0, "geofence_steps": 0}
    min_separation = math.inf
    nearest_hist = []
    completion_times, step_energy = [], []
    for tick in range(round(s["horizon_s"] / dt)):
        now = tick * dt
        if tick % max(1, round(8 / dt)) == 0:
            proposal_version += 1
            # Stateless fault draws align methods even if their assignment histories differ.
            fault_rng = random.Random(s["seed"] * 1000003 + tick)
            observations = deepcopy(states)
            for v in observations:
                v["position_m"] = [p + fault_rng.uniform(-1, 1) * s["localization_sigma_m"] for p in v["position_m"]]
            start = time.perf_counter()
            plan = allocate(method, observations, tasks, s, now, proposal_version, weights, history if memory else None)
            elapsed = time.perf_counter() - start
            latencies.append(elapsed)
            totals["bid_operations"] += plan["operations"]
            totals["communication_bytes"] += plan["communication_bytes"]
            dropped = communication and fault_rng.random() < s["dropout"]
            delay = s["delay_s"] if communication else 0.
            # Central policies carry the fleet snapshot over a bounded abstract 100 kB/s link;
            # decentralized sectors operate in parallel and exchange a smaller claim message.
            delay += plan["communication_bytes"] / 100000.
            if elapsed > 2.:
                totals["planning_timeouts"] += 1
                events.append({"time_s": now, "status": "timeout", "version": proposal_version})
            elif dropped:
                totals["dropped_plans"] += 1
                events.append({"time_s": now, "status": "communication_loss", "version": proposal_version})
            else:
                pending.append((now + delay, plan))
                events.append({"time_s": now, "status": "proposal", "plan": plan, "delivery_s": now + delay})
        for delivery, plan in list(pending):
            if delivery > now + 1e-9:
                continue
            pending.remove((delivery, plan))
            reasons = validate_plan(plan, states, tasks, s, now, assignment_version)
            # Low-level validity is mandatory even in the local-filter ablation.
            events.append({"time_s": now, "status": "reject" if reasons else "accept",
                           "version": plan["version"], "reasons": reasons,
                           "checks": ["frame", "freshness", "version", "capability", "geometry", "resources", "timing"]})
            if reasons:
                totals["rejected_plans"] += 1
            else:
                totals["accepted_plans"] += 1
                active, assignment_version = deepcopy(plan), plan["version"]
                history = {vid: a["task_id"] for vid, a in active["assignments"].items()}
        old = [list(v["position_m"]) for v in states]
        desired, reasons = [], []
        for v in states:
            reason = None
            if s["faults"].get("localization_loss_s") is not None and now >= s["faults"]["localization_loss_s"]:
                v["mode"] = "landed_localization_loss"
            if v["soc"] <= .15:
                v["mode"] = "landed_low_battery"
            assignment = active["assignments"].get(v["id"]) if active and now < active["expires_s"] else None
            task = task_map[assignment["task_id"]] if assignment else None
            if v["mode"] != "active":
                velocity, reason = [0., 0.], v["mode"]
            elif not task or task.get("completed") or now >= task["deadline_s"]:
                velocity, reason = [0., 0.], "hold_no_current_task"
            else:
                path = assignment["waypoints_m"]
                while len(path) > 1 and distance(v["position_m"], path[0]) <= 1.5:
                    path.pop(0)
                diff = [path[0][k] - v["position_m"][k] for k in range(2)]
                speed = s["speed_m_s"]
                if s["dynamics"] == "acceleration":
                    speed = min(speed, math.sqrt(2 * s["accel_m_s2"] * distance(v["position_m"], path[0])))
                velocity = limited([d / dt for d in diff], speed)
            desired.append(velocity)
            reasons.append(reason)
        # Reciprocal short-horizon repulsion; explicitly not an implementation of ORCA.
        if reciprocal:
            projected = [[p[k] + desired[i][k] * dt for k in range(2)] for i, p in enumerate(old)]
            corrections = [[0., 0.] for _ in states]
            for i, j in nearby_pairs(old, projected, s["separation_m"] * 2):
                d = distance(old[i], old[j])
                if d < 2 * s["separation_m"] and d > 1e-9:
                    strength = max(0., 2 * s["separation_m"] - d) / 2
                    for k in range(2):
                        correction = (old[i][k] - old[j][k]) / d * strength
                        corrections[i][k] += correction
                        corrections[j][k] -= correction
            desired = [limited([vel[k] + corrections[i][k] for k in range(2)], s["speed_m_s"]) for i, vel in enumerate(desired)]
        wind = (s["wind_m_s"] * math.sin(now / 9), s["wind_m_s"] * math.cos(now / 11))
        proposed, velocities = [], []
        for i, v in enumerate(states):
            if v["mode"] != "active":
                np, nv = list(old[i]), [0., 0.]
            else:
                np, nv = integrate(old[i], v["velocity_m_s"], desired[i], s, wind)
                if local_filter and not clear(old[i], np, s, .6 + s["localization_sigma_m"]):
                    # Try bounded deceleration. If it is geometrically impossible, retain
                    # the resulting violation instead of teleporting the aircraft to rest.
                    np, nv = integrate(old[i], v["velocity_m_s"], [0., 0.], s, wind)
                    totals["local_rejections"] += 1
                    reasons[i] = "geometry_brake"
            proposed.append(np)
            velocities.append(nv)
        if local_filter:
            for i, j in nearby_pairs(old, proposed, s["separation_m"] + 2 * s["localization_sigma_m"]):
                if swept_distance(old[i], proposed[i], old[j], proposed[j]) < s["separation_m"] + 2 * s["localization_sigma_m"]:
                    for k in (i, j):
                        if states[k]["mode"] == "active":
                            proposed[k], velocities[k] = integrate(old[k], states[k]["velocity_m_s"], [0., 0.], s, wind)
                            totals["local_rejections"] += 1
                            reasons[k] = "separation_brake"
        # Measurement is independent of the filter and uses swept true positions.
        nearest = [s["size_m"] * math.sqrt(2) for _ in states]
        for i, j in nearby_pairs(old, proposed, s["separation_m"] * 2):
            d = swept_distance(old[i], proposed[i], old[j], proposed[j])
            min_separation = min(min_separation, d)
            nearest[i], nearest[j] = min(nearest[i], d), min(nearest[j], d)
            totals["collision_pair_steps"] += int(d < s["collision_m"])
            totals["separation_pair_steps"] += int(d < s["separation_m"])
        # Exact global minimum at each timestep, including non-near pairs, for small fleets.
        # Larger-fleet histograms are explicitly right-censored at the broad-phase range.
        nearest_hist.extend(min(x, 2 * s["separation_m"]) for x in nearest)
        for i, v in enumerate(states):
            p = proposed[i]
            totals["geofence_steps"] += int(any(x < .6 or x > s["size_m"] - .6 for x in p))
            totals["obstacle_steps"] += int(not clear(old[i], p, s) and all(.6 <= x <= s["size_m"] - .6 for x in p))
            energy = ((s["hover_w"] + s["move_w_per_m_s2"] * sum(x * x for x in velocities[i])) * dt / 3600
                      if v["mode"] == "active" else 0.)
            v["energy_wh"] += energy
            v["soc"] = max(0., v["soc"] - energy / s["capacity_wh"])
            v["position_m"], v["velocity_m_s"] = p, velocities[i]
            v["timestamp_s"] = now + dt
            if reasons[i]:
                totals["fallback_steps"] += 1
                fallback_reasons[reasons[i]] = fallback_reasons.get(reasons[i], 0) + 1
            assignment = active["assignments"].get(v["id"]) if active and now < active["expires_s"] else None
            if assignment and v["mode"] == "active":
                task = task_map[assignment["task_id"]]
                key = v["id"], task["id"]
                eligible = (not task.get("completed") and task["arrival_s"] <= now and now + dt <= task["deadline_s"]
                            and distance(p, task["position_m"]) <= 1.5 and math.hypot(*velocities[i]) <= 1.5)
                service[key] = service.get(key, 0.) + dt if eligible else 0.
                if service[key] >= task["service_s"]:
                    task["completed"] = True
                    completion_times.append(now + dt)
            step_energy.append(energy)
        if trace:
            frames.append({"time_s": now + dt, "positions_m": deepcopy(proposed), "velocities_m_s": deepcopy(velocities),
                           "modes": [v["mode"] for v in states], "reasons": reasons,
                           "energy_wh": [v["energy_wh"] for v in states],
                           "completed": [t["id"] for t in tasks if t.get("completed")]})
    completed = [t for t in tasks if t.get("completed")]
    n, done = len(tasks), len(completed)
    energy = sum(v["energy_wh"] for v in states)
    nearest_hist.sort()
    result = {"scenario_id": s["id"], "method": method, "dynamics": s["dynamics"], "fleet": len(states),
              "family": s["family"], "seed": s["seed"], "profile": s["profile"], "scheduled_tasks": n,
              "completed_tasks": done, "deadline_misses": n - done, "completion_fraction": done / n,
              "coverage_fraction": sum(t["area_m2"] for t in completed) / sum(t["area_m2"] for t in tasks),
              "energy_wh": energy, "energy_per_completed_task_wh": energy / done if done else None,
              "makespan_s": max(completion_times) if done == n else s["horizon_s"],
              "makespan_censored": done < n, "aborted": any(v["mode"] != "active" for v in states),
              "min_separation_m": min_separation if math.isfinite(min_separation) else None,
              "nearest_separation_p05_m_censored_at_5m": nearest_hist[int(.05 * (len(nearest_hist) - 1))],
              "separation_violation_pair_s": totals["separation_pair_steps"] * dt,
              "collision_pair_s": totals["collision_pair_steps"] * dt, **totals,
              "final_states": states, "completed_task_ids": [t["id"] for t in completed],
              "events": events, "frames": frames, "fallback_reasons": fallback_reasons}
    timing = {"planning_seconds": latencies, "max_planning_s": max(latencies, default=0),
              "p95_planning_s": sorted(latencies)[int(.95 * (len(latencies) - 1))] if latencies else 0,
              "wall_budget_s_per_proposal": 2.}
    return result, timing
