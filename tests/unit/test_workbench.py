"""T2 authored fixtures; analytic geometry/dynamics cases are T1."""
from copy import deepcopy
import math
import random
import unittest
from drone_coordination.allocation import allocate, METHODS
from drone_coordination.contracts import validate_plan, validate_scenario
from drone_coordination.geometry import route, clear, swept_distance, nearby_pairs
from drone_coordination.scenarios import scenario
from drone_coordination.simulation import integrate, run


class Contracts(unittest.TestCase):
    def setUp(self):
        self.s = scenario(10, 4)
        self.states = deepcopy(self.s["vehicles"])
        for v in self.states:
            v["mode"] = "active"
        self.plan = allocate("auction", self.states, self.s["tasks"], self.s, 0, 1)

    def test_valid_and_stale(self):
        self.assertEqual(validate_plan(self.plan, self.states, self.s["tasks"], self.s, 0, 0), [])
        self.assertIn("stale", validate_plan(self.plan, self.states, self.s["tasks"], self.s, 4, 0))
        p = deepcopy(self.plan); p["cutoff_s"] = 1
        self.assertIn("stale", validate_plan(p, self.states, self.s["tasks"], self.s, 0, 0))

    def test_frame_and_version(self):
        p = deepcopy(self.plan); p["frame"] = "NED"
        self.assertTrue(validate_plan(p, self.states, self.s["tasks"], self.s, 0, 0))
        self.assertIn("assignment_version", validate_plan(self.plan, self.states, self.s["tasks"], self.s, 0, 1))

    def test_resources(self):
        p = deepcopy(self.plan); p["resource_wh"] = 0
        self.assertIn("understated_resource", validate_plan(p, self.states, self.s["tasks"], self.s, 0, 0))
        states = deepcopy(self.states)
        for v in states: v["soc"] = .1
        self.assertIn("resource_or_deadline", validate_plan(self.plan, states, self.s["tasks"], self.s, 0, 0))

    def test_nonfinite_trajectory(self):
        p = deepcopy(self.plan)
        next(iter(p["assignments"].values()))["waypoints_m"][0][0] = math.nan
        self.assertIn("nonfinite_waypoint", validate_plan(p, self.states, self.s["tasks"], self.s, 0, 0))

    def test_unknown_capability(self):
        states = deepcopy(self.states)
        for v in states: v["payloads"] = ["unsupported"]
        self.assertIn("unavailable_capability", validate_plan(self.plan, states, self.s["tasks"], self.s, 0, 0))

    def test_duplicate_task(self):
        p = deepcopy(self.plan)
        a, b = list(p["assignments"])[:2]
        p["assignments"][b] = deepcopy(p["assignments"][a])
        self.assertIn("duplicate_task", validate_plan(p, self.states, self.s["tasks"], self.s, 0, 0))

    def test_scenario_rejections(self):
        for field, value in [("frame", "NED"), ("vehicle_class", "fixed_wing"), ("dt_s", 0),
                             ("capacity_wh", math.inf), ("dropout", 2), ("speed_m_s", True)]:
            s = deepcopy(self.s); s[field] = value
            with self.assertRaises(ValueError): validate_scenario(s)
        s = deepcopy(self.s); s["vehicles"][1]["id"] = s["vehicles"][0]["id"]
        with self.assertRaises(ValueError): validate_scenario(s)


class GeometryAndDynamics(unittest.TestCase):
    def test_swept_crossing(self):
        self.assertEqual(swept_distance([0, 0], [10, 0], [5, -5], [5, 5]), 0)
        self.assertAlmostEqual(swept_distance([0, 0], [10, 0], [0, 4], [10, 4]), 4)

    def test_broadphase_no_missed_violations(self):
        rng = random.Random(42)
        old = [[rng.uniform(-20, 20), rng.uniform(-20, 20)] for _ in range(60)]
        new = [[p[0] + rng.uniform(-10, 10), p[1] + rng.uniform(-10, 10)] for p in old]
        candidates = set(nearby_pairs(old, new, 2.5))
        for i in range(len(old)):
            for j in range(i + 1, len(old)):
                if swept_distance(old[i], new[i], old[j], new[j]) < 2.5:
                    self.assertIn((i, j), candidates)

    def test_constant_acceleration(self):
        s = scenario(1, 2, dynamics="acceleration")
        s["dt_s"] = .5
        p, v = integrate([0, 0], [0, 0], [5, 0], s)
        self.assertEqual(v, [1., 0.])
        self.assertEqual(p, [.25, 0.])
        p2, v2 = integrate(p, v, [5, 0], s)
        self.assertEqual(p2, [1., 0.]); self.assertEqual(v2, [2., 0.])

    def test_route_around_wall(self):
        s = scenario(2, 4, family="blocks")
        a, b = [4, 24], [44, 24]
        path = route(a, b, s)
        self.assertIsNotNone(path)
        for p in path:
            self.assertTrue(clear(a, p, s)); a = p
        self.assertEqual(path[-1], b)


class Simulation(unittest.TestCase):
    def test_replay_all_methods(self):
        for method in METHODS:
            s = scenario(21, 4)
            a, _ = run(s, method); b, _ = run(s, method)
            self.assertEqual(a, b)
            self.assertEqual(a["completed_tasks"] + a["deadline_misses"], a["scheduled_tasks"])
            self.assertEqual(a["accepted_plans"], sum(e["status"] == "accept" for e in a["events"]))

    def test_energy_independent_hover(self):
        s = scenario(5, 2); s["dropout"] = 1
        r, _ = run(s)
        expected = 2 * s["hover_w"] * s["horizon_s"] / 3600
        self.assertAlmostEqual(r["energy_wh"], expected, places=10)
        self.assertEqual(r["completed_tasks"], 0)
        self.assertEqual(r["dropped_plans"], 10)

    def test_faults_remain_outcomes(self):
        r, _ = run(scenario(6, 4, 6))
        self.assertTrue(r["aborted"])
        self.assertTrue(all(v["mode"] == "landed_localization_loss" for v in r["final_states"]))

    def test_known_completion(self):
        s = scenario(9, 2)
        for v, t in zip(s["vehicles"], s["tasks"]):
            t["position_m"] = list(v["position_m"])
        r, _ = run(s)
        self.assertEqual(r["completed_tasks"], 2)

    def test_dynamic_acceleration_bound(self):
        s = scenario(3, 2, dynamics="acceleration")
        r, _ = run(s, trace=True)
        previous = [[0., 0.] for _ in s["vehicles"]]
        for frame in r["frames"]:
            for a, b in zip(previous, frame["velocities_m_s"]):
                self.assertLessEqual(math.hypot(b[0] - a[0], b[1] - a[1]), s["accel_m_s2"] * s["dt_s"] + 1e-9)
            previous = frame["velocities_m_s"]


if __name__ == "__main__":
    unittest.main()
