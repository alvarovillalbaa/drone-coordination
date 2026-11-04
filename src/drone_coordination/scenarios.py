"""Seeded, authored T2 fixtures. No measured aircraft or civilian locations."""
import math
import random
from .contracts import validate_scenario
from .geometry import clear, distance


def scenario(seed=0, fleet=4, profile=0, family="open", dynamics="kinematic"):
    rng = random.Random(seed)
    side = max(6, math.ceil(math.sqrt(fleet)) + 2)
    size, cell = side * 8., 8.
    dense = profile % 2
    obstacles = []
    if family == "blocks":
        obstacles = [[size * .42, size * .3, size * .58, size * .7]]
        if dense:
            obstacles.append([size * .7, size * .2, size * .78, size * .45])
    elif family == "corridor":
        obstacles = [[size * .4, .7, size * .6, size * .42],
                     [size * .4, size * .58, size * .6, size - .7]]
    elif family not in ("open", "training-open", "training-blocks"):
        raise ValueError("unknown map family")
    if family == "training-blocks":
        obstacles = [[size * .3, size * .35, size * .45, size * .6]]
    s = {"schema": "ae04-scenario-v1", "id": f"map-{seed}-n{fleet}-p{profile}-{dynamics}",
         "seed": seed, "family": family, "profile": profile, "frame": "ENU", "altitude_m": 20.,
         "vehicle_class": "multirotor", "dynamics": dynamics, "size_m": size, "cell_m": cell,
         "dt_s": 1., "horizon_s": 80., "speed_m_s": 5., "accel_m_s2": 2.,
         "separation_m": 2.5, "collision_m": 1., "delay_s": (0., 1., 3., 5.)[profile % 4],
         "dropout": (0., .1, .25, .5)[profile % 4], "localization_sigma_m": (0., .1, .4, .8)[profile % 4],
         "wind_m_s": .3 * (profile % 3), "capacity_wh": 20., "hover_w": 180.,
         "move_w_per_m_s2": 2., "obstacles_m": obstacles, "vehicles": [], "tasks": [],
         "faults": {"localization_loss_s": 35. if profile == 6 else None,
                    "low_battery_vehicle": "v000" if profile in (4, 7) else None}}
    slots = [[(i + .5) * cell, (j + .5) * cell] for i in range(side) for j in range(side)
             if clear([(i + .5) * cell, (j + .5) * cell], [(i + .5) * cell, (j + .5) * cell], s)]
    rng.shuffle(slots)
    for i in range(fleet):
        s["vehicles"].append({"id": f"v{i:03}", "position_m": slots[i],
                              "payloads": ["camera", "thermal"] if not dense or i % 3 == 0 else ["camera"],
                              "soc": .16 if s["faults"]["low_battery_vehicle"] == f"v{i:03}" else 1.,
                              "timestamp_s": 0., "velocity_m_s": [0., 0.],
                              "covariance_m2": s["localization_sigma_m"] ** 2, "mode": "active"})
    # Spatially separate tasks; area weights make coverage distinct from task count.
    rng.shuffle(slots)
    for i in range(fleet):
        arrival = float((i % 3) * 12) if profile & 2 else 0.
        s["tasks"].append({"id": f"t{i:03}", "position_m": slots[i], "arrival_s": arrival,
                           "deadline_s": 60. + float(i % 3) * 8, "service_s": 2.,
                           "payload": "thermal" if dense and i % 4 == 0 else "camera",
                           "priority": float(1 + i % 3), "area_m2": 64. if i % 2 == 0 else 16.})
    return validate_scenario(s)
