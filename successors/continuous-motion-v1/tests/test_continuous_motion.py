import math
import unittest
from fractions import Fraction as F
from unittest.mock import patch

import continuous_motion as cm
from drone_coordination.geometry import swept_distance
from drone_coordination.simulation import integrate
from drone_coordination.scenarios import scenario


def curve(p, b=(0, 0), c=(0, 0)):
    return tuple(tuple(F(x) for x in vector) for vector in (p, b, c))


class ContinuousMotionTests(unittest.TestCase):
    def test_reachable_curved_collision_and_analytic_duration(self):
        s = scenario(1, 2, dynamics="acceleration")
        s.update(accel_m_s2=8., collision_m=.5)
        self.assertEqual(integrate([8, 13], [0, 0], [2, -4], s), ([9., 11.], [2., -4.]))
        p1, v1 = integrate([9, 11], [2, -4], [2, 4], s)
        a = cm.motion_curve([9, 11], [2, -4], p1, v1, 1., [0, 0], "active", 8.)
        b = curve([10, 10])
        self.assertEqual(swept_distance([9, 11], p1, [10, 10], [10, 10]), 1.)
        result = cm.measure_pair(a, b, {"collision": .5}, 1.)
        self.assertEqual(result["minimum_distance_m_lower"], 0.)
        self.assertEqual(result["minimum_distance_m_upper"], 0.)
        duration = result["thresholds"]["collision"]
        exact = math.sqrt((math.sqrt(2) - 1) / 2)
        self.assertEqual(duration["status"], "violation")
        self.assertLessEqual(duration["duration_s_lower"], exact)
        self.assertGreaterEqual(duration["duration_s_upper"], exact)
        self.assertLess(duration["duration_s_upper"] - duration["duration_s_lower"], 4e-12)

    def test_zero_acceleration_matches_independent_linear_geometry(self):
        a = cm.motion_curve([-2, 1], [4, 0], [2, 1], [4, 0], 1, [0, 0], "active", 1)
        result = cm.measure_pair(a, curve([0, 0]), {"separation": 2}, 1)
        self.assertEqual(result["minimum_distance_m_lower"], 1.)
        self.assertEqual(result["minimum_distance_m_upper"], 1.)
        exact = math.sqrt(3) / 2
        interval = result["thresholds"]["separation"]
        self.assertLessEqual(interval["duration_s_lower"], exact)
        self.assertGreaterEqual(interval["duration_s_upper"], exact)

    def test_flat_paths_strict_threshold_and_zero_relative_motion(self):
        for distance, status, duration in [(1, "clear", 0), (.5, "violation", 2), (2, "clear", 0)]:
            result = cm.measure_pair(curve([distance, 0], [2, 3], [1, -1]),
                                     curve([0, 0], [2, 3], [1, -1]), {"test": 1}, 2)
            self.assertEqual(result["thresholds"]["test"],
                             {"status": status, "duration_s_lower": duration, "duration_s_upper": duration})

    def test_tangent_threshold_root_is_not_inside(self):
        result = cm.measure_pair(curve([-1, 1], [2, 0]), curve([0, 0]), {"test": 1}, 1)
        self.assertEqual(result["thresholds"]["test"],
                         {"status": "clear", "duration_s_lower": 0., "duration_s_upper": 0.})

    def test_irrational_tangency_retains_numerical_ambiguity(self):
        # Q=(u^2-1/2)^2+1, minimum is1 at sqrt(1/2). Degree4 squared distance.
        result = cm.measure_pair(curve([1, -.5], [0, 0], [0, 1]), curve([0, 0]), {"test": 1}, 1)
        threshold = result["thresholds"]["test"]
        self.assertEqual(threshold["status"], "indeterminate")
        self.assertEqual(threshold["duration_s_lower"], 0.)
        self.assertGreater(threshold["duration_s_upper"], 0.)
        self.assertLess(threshold["duration_s_upper"], 2e-12)

    def test_sturm_distinct_repeated_endpoint_and_close_roots(self):
        # (u-1/4)^2*(u-3/4)^2: even roots must survive square-free reduction.
        p = [F(9, 256), F(-3, 8), F(11, 8), F(-2), F(1)]
        self.assertEqual(cm.root_brackets(p), [(F(1, 4), F(1, 4)), (F(3, 4), F(3, 4))])
        self.assertEqual(cm.root_brackets([0, 1, -1]), [])  # endpoints only
        self.assertEqual(cm.root_brackets([1, 0, 1]), [])
        a, b = F(1, 2), F(1, 2) + F(1, 2 ** 45)
        roots = cm.root_brackets([a * b, -a - b, F(1)])
        self.assertEqual(len(roots), 2)
        for root, bracket in zip([a, b], roots):
            self.assertLessEqual(bracket[0], root)
            self.assertGreaterEqual(bracket[1], root)
        self.assertLessEqual(roots[0][1], roots[1][0])

    def test_multiple_threshold_crossings_duration(self):
        # Relative x=(u-1/4)(u-3/4), inside |x|<1/32: four crossings.
        q = cm.squared_distance(curve([F(3, 16), 0], [-1, 0], [1, 0]), curve([0, 0]))
        lo, hi = cm.strict_duration(q, F(1, 32), F(2))
        exact = 4 * (math.sqrt(3 / 32) - math.sqrt(1 / 32))
        self.assertLessEqual(float(lo), exact)
        self.assertGreaterEqual(float(hi), exact)
        self.assertLess(float(hi - lo), 1e-11)

    def test_rational_interval_enclosure_and_curve_aabb_extremum(self):
        p = [F(2), F(-3), F(5), F(-2), F(1)]
        lo, hi = cm.interval_value(p, F(1, 5), F(4, 5))
        for i in range(20, 81):
            value = cm.evaluate(p, F(i, 100))
            self.assertLessEqual(lo, value)
            self.assertGreaterEqual(hi, value)
        a = cm.curve_bounds(curve([0, 0], [0, -4], [0, 4]))
        self.assertEqual(a, [(0, 0), (-1, 0)])
        self.assertEqual(cm.box_lower_squared(a, cm.curve_bounds(curve([3, -2]))), 10)

    def test_wind_stopping_and_invalid_model_inputs(self):
        moving = cm.motion_curve([0, 0], [1, 0], [1.5, 1], [1, 0], 1, [.5, 1], "active", 1)
        self.assertEqual(moving[1], (F(3, 2), F(1)))
        self.assertEqual(cm.motion_curve([1, 2], [3, 4], [1, 2], [0, 0], 1, [1, 1],
                                         "landed_low_battery", 1), curve([1, 2]))
        for value in [math.nan, math.inf, -math.inf, None, True, "1"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                cm.motion_curve([value, 0], [0, 0], [0, 0], [0, 0], 1, [0, 0], "active", 1)
        for p1, v1, mode in [([1, 0], [0, 0], "active"), ([2, 0], [4, 0], "active"),
                             ([1, 0], [0, 0], "landed_low_battery"), ([0, 0], [0, 0], "invented")]:
            with self.assertRaises(ValueError):
                cm.motion_curve([0, 0], [0, 0], p1, v1, 1, [0, 0], mode, 1)

    def test_bounded_numerics_refuses_instead_of_claiming_clear(self):
        with patch.object(cm, "MAX_INTERVALS", 1), self.assertRaises(cm.UnsupportedNumerics):
            cm.root_brackets([F(-1, 2), F(0), F(1)])

    def test_distance_scaling_underflow_overflow_and_integer_domain(self):
        for distance in [1e-200, 1e200, 5e-324]:
            with self.subTest(distance=distance):
                result = cm.measure_pair(curve([distance, 0]), curve([0, 0]), {"test": 1}, 1)
                self.assertLessEqual(F(result["minimum_distance_m_lower"]), F(distance))
                self.assertGreaterEqual(F(result["minimum_distance_m_upper"]), F(distance))
        with self.assertRaises(cm.UnsupportedNumerics):
            cm.sqrt_outward(F(10) ** 1000, 1)
        with self.assertRaises(ValueError):
            cm.number(10 ** 1000)


if __name__ == "__main__":
    unittest.main()
