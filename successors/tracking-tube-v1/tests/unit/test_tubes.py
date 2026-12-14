"""Authored exact T2 controls, with no source trajectory evaluation."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit_reference as ref
import source
import tubes


def card(p='0', v='0', a='0'):
    return {'position': p, 'velocity': v, 'acceleration': a}


def curve(x=0, y=0, vx=0, vy=0, ax=0, ay=0):
    return tuple(tuple(map(F, value)) for value in [(x, y), (vx, vy), (ax, ay)])


class TrackingControls(unittest.TestCase):
    def test_radius_double_integration(self):
        self.assertEqual(tubes.radius(card('1/20', '1/10', '1/5'), F(2), 2),
                         (F(1, 10), F(2, 5), F(4, 5)))

    def test_stopped_pair_keeps_only_position_error(self):
        self.assertEqual(tubes.radius(card('1/20', '1', '1'), F(1), 0), (F(1, 10), 0, 0))

    def test_one_active_vehicle_uses_one_dynamic_radius(self):
        self.assertEqual(tubes.radius(card('1', '2', '4'), F(1), 1), (F(2), F(2), F(2)))

    def test_negative_bound_refused(self):
        for c in [card('-1'), card(v='-1'), card(a='-1')]:
            with self.assertRaises(ValueError):
                tubes.card_values(c)

    def test_invalid_duration_or_active_count_refused(self):
        for dt, count in [(F(0), 1), (F(-1), 1), (F(1), 3)]:
            with self.assertRaises(ValueError):
                tubes.radius(card(), dt, count)

    def test_bernstein_conversion_exact_at_multiple_points(self):
        p = tuple(map(F, [3, -2, 7, -4, 1])); b = tubes.bernstein(p)
        for u in [F(0), F(1, 7), F(1, 2), F(1)]:
            value = sum((b[k] * comb(4, k) * u ** k * (1 - u) ** (4 - k) for k in range(5)), F(0))
            self.assertEqual(value, tubes.evaluate(p, u))

    def test_de_casteljau_child_curves(self):
        p = tuple(map(F, [3, -2, 7, -4, 1])); left, right = tubes.split(tubes.bernstein(p))
        for u in [F(0), F(1, 3), F(1)]:
            for values, target in [(left, u / 2), (right, (1 + u) / 2)]:
                value = sum((values[k] * comb(4, k) * u ** k * (1 - u) ** (4 - k) for k in range(5)), F(0))
                self.assertEqual(value, tubes.evaluate(p, target))

    def test_static_clearance(self):
        self.assertEqual(tubes.classify((F(3),))['status'], 'ROBUST_CLEAR')

    def test_static_overlap_has_exact_witness(self):
        result = tubes.classify((F(-1),))
        self.assertEqual(result['status'], 'BALL_OVERLAP')
        self.assertLess(tubes.evaluate((F(-1),), F(result['witness_u'])), 0)

    def test_strict_threshold_equality_is_clear(self):
        self.assertEqual(tubes.classify((F(0),) * 5)['status'], 'ROBUST_CLEAR')

    def test_even_multiplicity_touch_is_not_overlap(self):
        self.assertEqual(tubes.classify((F(1, 4), F(-1), F(1), F(0), F(0)))['status'], 'ROBUST_CLEAR')

    def test_narrow_interior_overlap(self):
        p = (F(1, 9) - F(1, 10 ** 8), F(-2, 3), F(1), F(0), F(0))
        result = tubes.classify(p)
        self.assertEqual(result['status'], 'BALL_OVERLAP')
        self.assertLess(tubes.evaluate(p, F(result['witness_u'])), 0)

    def test_resource_exhaustion_stays_indeterminate(self):
        p = (F(1, 16) - F(1, 1000), F(-1, 2), F(1), F(0), F(0))
        self.assertEqual(tubes.classify(p, maximum_depth=0)['status'], 'INDETERMINATE')

    def test_negative_curved_interior_missed_by_endpoints(self):
        p = (F(1), F(-8), F(8), F(0), F(0))
        self.assertGreater(tubes.evaluate(p, F(0)), 0); self.assertGreater(tubes.evaluate(p, F(1)), 0)
        self.assertEqual(tubes.classify(p)['status'], 'BALL_OVERLAP')

    def test_independent_component_convolution(self):
        a = curve(3, 2, -1, 4, 2, -2); b = curve(1, 0, 2, -1, 0, 3)
        c = card('1/5', '1/10', '1/20'); dt = F(1, 2); threshold = F(3)
        first = tubes.polynomial(source.cm.squared_distance(a, b), threshold, tubes.radius(c, dt, 1))
        self.assertEqual(first, ref.polynomial(a, b, c, dt, 1, threshold))

    def test_larger_ball_can_remove_nominal_clearance(self):
        q = (F(4),)
        nominal = tubes.polynomial(q, F(1), tubes.radius(card(), F(1), 2))
        large = tubes.polynomial(q, F(1), tubes.radius(card('1'), F(1), 2))
        self.assertEqual(tubes.classify(nominal)['status'], 'ROBUST_CLEAR')
        self.assertEqual(tubes.classify(large)['status'], 'BALL_OVERLAP')

    def test_nested_ball_polynomial_monotonicity(self):
        q = (F(9), F(-3), F(1))
        first = tubes.polynomial(q, F(1), tubes.radius(card('1/10', '1/20', '1/10'), F(1), 2))
        second = tubes.polynomial(q, F(1), tubes.radius(card('1/5', '1/10', '1/5'), F(1), 2))
        for u in [F(0), F(1, 3), F(1)]:
            self.assertLessEqual(tubes.evaluate(second, u), tubes.evaluate(first, u))

    def test_length_unit_covariance(self):
        q = (F(9), F(-3), F(1)); r = (F(1, 5), F(1, 10), F(1, 20))
        base = tubes.polynomial(q, F(1), r)
        scaled = tubes.polynomial([x * 10000 for x in q], F(100), [x * 100 for x in r])
        self.assertEqual(tuple(x * 10000 for x in base), scaled)

    def test_time_unit_covariance(self):
        a = tubes.radius(card('1', '2', '4'), F(1), 2)
        b = tubes.radius(card('1', '1', '1'), F(2), 2)
        self.assertEqual(a, b)

    def test_independent_critical_point_clearance(self):
        p = (F(2), F(-2), F(2), F(0), F(0)); primary = tubes.classify(p)
        self.assertEqual(ref.check(p, primary, source.cm), 'STURM_CLEAR_CONFIRMED')

    def test_forged_overlap_witness_refused(self):
        with self.assertRaises(ValueError):
            ref.check((F(1),) * 5, {'status': 'BALL_OVERLAP', 'witness_u': '1/2'}, source.cm)

    def test_independent_quadratic_axis_bounds(self):
        c = curve(1, 2, -4, 6, 4, -6)
        self.assertEqual(ref.bounds(c), source.cm.curve_bounds(c))
        self.assertEqual(ref.bounds(c)[0], (F(0), F(1)))

    def test_invalid_polynomial_or_threshold_refused(self):
        for p in [(), (F(1),) * 6]:
            with self.assertRaises(ValueError):
                tubes.classify(p)
        with self.assertRaises(ValueError):
            tubes.polynomial((F(1),), F(0), (F(0),) * 3)


if __name__ == '__main__':
    unittest.main()

