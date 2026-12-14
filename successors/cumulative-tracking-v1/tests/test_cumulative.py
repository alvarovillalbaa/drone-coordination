"""Exposed T2 controls for error memory, quartics and full-time witnesses."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import records
import kernel
import reference
import history


class CumulativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = {'id': 'exposed', 'position': '1/20', 'velocity': '1/20', 'acceleration': '1/10'}
        cls.protocol = records.load(records.HERE/'protocol.json')
        cls.first = ((Q(4), Q(0)), (Q(0), Q(0)), (Q(0), Q(0)))
        cls.second = ((Q(0), Q(0)), (Q(0), Q(0)), (Q(0), Q(0)))

    def test_original_epoch_active_parity(self):
        self.assertEqual(kernel.radius(self.card, Q(0), Q(1), 2, 'local'), kernel.radius(self.card, Q(0), Q(1), 2, 'cumulative'))

    def test_small_card_local_radius(self):
        self.assertEqual(sum(kernel.radius(self.card, Q(0), Q(1), 2, 'local')), Q(3, 10))

    def test_ten_second_cumulative_radius(self):
        self.assertEqual(kernel.radius(self.card, Q(10), Q(1), 0, 'cumulative')[0], Q(111, 10))

    def test_stopped_reference_does_not_reset(self):
        self.assertEqual(kernel.radius(self.card, Q(10), Q(1), 0, 'cumulative'), kernel.radius(self.card, Q(10), Q(1), 2, 'cumulative'))
        self.assertEqual(kernel.radius(self.card, Q(10), Q(1), 0, 'local'), (Q(1, 10), Q(0), Q(0)))

    def test_radius_continuity_across_ticks(self):
        for tick in (0, 1, 9, 79):
            left = kernel.radius(self.card, Q(tick), Q(1), 2, 'cumulative')
            right = kernel.radius(self.card, Q(tick+1), Q(1), 0, 'cumulative')
            self.assertEqual(sum(left), right[0])

    def test_independent_interpolated_coefficients(self):
        for t in (Q(0), Q(3, 2), Q(79)):
            for d in ('local', 'cumulative'):
                for active in range(3):
                    self.assertEqual(kernel.radius(self.card, t, Q(1, 4), active, d), reference.radius(self.card, t, Q(1, 4), active, d))

    def test_global_contains_local(self):
        for active in range(3):
            local = kernel.radius(self.card, Q(3), Q(1), active, 'local'); global_ = kernel.radius(self.card, Q(3), Q(1), active, 'cumulative')
            self.assertTrue(all(a <= b for a, b in zip(local, global_)))

    def test_zero_card(self):
        card = dict(self.card, position='0', velocity='0', acceleration='0')
        self.assertEqual(kernel.radius(card, Q(79), Q(1), 2, 'cumulative'), (0, 0, 0))

    def test_radius_domain(self):
        for t, dt, active, domain in ((Q(-1), Q(1), 1, 'local'), (Q(0), Q(0), 1, 'local'), (Q(0), Q(1), 3, 'cumulative'), (Q(0), Q(1), 1, 'wrong')):
            with self.assertRaises(ValueError):
                kernel.radius(self.card, t, dt, active, domain)

    def test_negative_budget(self):
        with self.assertRaises(ValueError):
            kernel.radius(dict(self.card, acceleration='-1'), Q(1), Q(1), 2, 'cumulative')

    def test_independent_distance_convolution(self):
        a = ((Q(2), Q(-3)), (Q(1), Q(4)), (Q(-1), Q(2)))
        self.assertEqual(kernel.squared(a, self.second), reference.squared(a, self.second))

    def test_quadratic_axis_extremum(self):
        a = ((Q(0), Q(1)), (Q(4), Q(-2)), (Q(-4), Q(0)))
        self.assertEqual(kernel.bounds(a), reference.bounds(a)); self.assertEqual(reference.bounds(a)[0], (Q(0), Q(1)))

    def test_independent_AABB(self):
        a, b = kernel.bounds(self.first), kernel.bounds(self.second)
        self.assertEqual(kernel.lower(a, b), reference.lower(a, b)); self.assertEqual(reference.lower(a, b), 16)

    def test_independent_quartic(self):
        q = kernel.squared(self.first, self.second); r = kernel.radius(self.card, Q(3), Q(1), 2, 'cumulative')
        self.assertEqual(kernel.polynomial(q, Q(1), r), reference.polynomial(q, Q(1), r))

    def test_reanchored_control_clear(self):
        q = kernel.squared(self.first, self.second); r = kernel.radius(self.card, Q(10), Q(1), 2, 'local')
        self.assertEqual(kernel.classify(kernel.polynomial(q, Q(1), r), self.protocol)['status'], 'ROBUST_CLEAR')

    def test_cumulative_control_overlap(self):
        q = kernel.squared(self.first, self.second); r = kernel.radius(self.card, Q(10), Q(1), 2, 'cumulative')
        self.assertEqual(kernel.classify(kernel.polynomial(q, Q(1), r), self.protocol)['status'], 'BALL_OVERLAP')

    def test_independent_certificate_selection(self):
        for q in ((Q(1), Q(0), Q(0), Q(0), Q(0)), (Q(-1), Q(0), Q(0), Q(0), Q(0)), (Q(3, 16), Q(-1), Q(1), Q(0), Q(0)), (Q(1, 4), Q(-1), Q(1), Q(0), Q(0))):
            self.assertEqual(kernel.classify(q, self.protocol), reference.classify(q, self.protocol))

    def test_independent_Sturm_clearance(self):
        q = (Q(1), Q(-1), Q(1), Q(0), Q(0)); result = kernel.classify(q, self.protocol)
        self.assertEqual(reference.verify_polynomial(q, result), 'Sturm_clearances')

    def test_strict_negative_point(self):
        q = (Q(-1), Q(0), Q(0), Q(0), Q(0)); result = kernel.classify(q, self.protocol)
        self.assertEqual(reference.verify_polynomial(q, result), 'exact_overlap_witnesses')

    def test_exact_contact_history(self):
        r = (Q(4), Q(0)); w = history.construct(r, Q(10), Q(1), self.card, [64, 128, 256])
        reference.verify_history(w, r, Q(10), Q(1), self.card); self.assertEqual(Q(w['actual_pair_distance_squared_m2_exact']), 0)

    def test_nonrational_direction_length(self):
        card = dict(self.card, position='13/20', velocity='0', acceleration='0'); r = (Q(1), Q(1))
        w = history.construct(r, Q(0), Q(1, 5), card, [64, 128, 256]); reference.verify_history(w, r, Q(0), Q(1, 5), card)

    def test_nominal_overlap_zero_history(self):
        r = (Q(1, 2), Q(0)); w = history.construct(r, Q(0), Q(1), self.card, [64])
        self.assertEqual(w['direction_exact'], ['0', '0']); reference.verify_history(w, r, Q(0), Q(1), self.card)

    def test_no_history_for_clear_point(self):
        with self.assertRaises(ValueError):
            history.construct((Q(100), Q(0)), Q(0), Q(1), self.card, [64])

    def test_forged_history_coefficient(self):
        r = (Q(4), Q(0)); w = history.construct(r, Q(10), Q(1), self.card, [64]); w['constant_acceleration_error_vehicle0_m_s2_exact'][0] = '1'
        with self.assertRaises(ValueError):
            reference.verify_history(w, r, Q(10), Q(1), self.card)

    def test_strict_exclusive_records(self):
        with tempfile.TemporaryDirectory(prefix='ae04-cumulative-') as temporary:
            p = Path(temporary)/'one.json'; records.write(p, {'value': '1/3'}); self.assertEqual(records.load(p), {'value': '1/3'})
            with self.assertRaises(FileExistsError):
                records.write(p, {})
            for raw in ('{"x":1,"x":2}', '{"x":NaN}'):
                p = Path(temporary)/'bad.json'; p.write_text(raw)
                with self.assertRaises(ValueError):
                    records.load(p)


if __name__ == '__main__':
    unittest.main()
