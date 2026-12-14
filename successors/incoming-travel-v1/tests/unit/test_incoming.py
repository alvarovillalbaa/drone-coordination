"""T1 mathematics and T2 authored finite-family controls; no source cohort."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import bounds
import record
import source


def scenario():
    return {'id': 'authored', 'size_m': 16, 'cell_m': 4, 'obstacles_m': [],
        'separation_m': 1, 'collision_m': .5, 'speed_m_s': 4, 'accel_m_s2': 2,
        'horizon_s': 100, 'faults': {'localization_loss_s': None},
        'hover_w': 1, 'move_w_per_m_s2': 2, 'capacity_wh': 100,
        'vehicles': [{'id': 'v0', 'position_m': [2, 2], 'payloads': ['camera'], 'soc': 1},
                     {'id': 'v1', 'position_m': [14, 14], 'payloads': ['camera'], 'soc': 1}],
        'tasks': [{'id': 'a', 'position_m': [6, 2], 'payload': 'camera', 'arrival_s': 0,
                   'service_s': 1, 'deadline_s': 100, 'priority': 1},
                  {'id': 'b', 'position_m': [10, 2], 'payload': 'camera', 'arrival_s': 0,
                   'service_s': 1, 'deadline_s': 100, 'priority': 1}]}


class Incoming(unittest.TestCase):
    def test_zero_endpoint(self):
        self.assertEqual(bounds.ticks(0, 4, 2, 512), 0)

    def test_speed_active(self):
        self.assertEqual(bounds.ticks(4, 1, 1000, 512), 12)

    def test_acceleration_active(self):
        self.assertEqual(bounds.ticks(1, 100, 1, 512), 10)

    def test_exact_speed_equality(self):
        self.assertEqual(bounds.ticks(Q(25, 36), 1, 100, 512), 5)

    def test_exact_acceleration_equality(self):
        self.assertEqual(bounds.ticks(Q(625, 9216), 100, 1, 512), 5)

    def test_above_speed_equality_needs_next_tick(self):
        self.assertEqual(bounds.ticks(Q(25, 36)+Q(1, 100000), 1, 100, 512), 6)

    def test_tick_resource_failure_is_not_infeasibility(self):
        with self.assertRaises(ValueError):
            bounds.ticks(100, 1, 1, 1)

    def test_invalid_distance_or_limit(self):
        for args in [(-1, 4, 2), (1, 0, 2), (1, 4, 0)]:
            with self.assertRaises(ValueError):
                bounds.ticks(*args, 512)

    def test_integer_roots_match_binary_search(self):
        for d2 in [Q(0), Q(1, 7), Q(1), Q(25, 36), Q(625, 9216), Q(3), Q(127, 3)]:
            for speed, acceleration in [(1, 2), (4, 1), (3, 7)]:
                self.assertEqual(bounds.ticks(d2, speed, acceleration, 512), audit.endpoint_ticks(d2, speed, acceleration, 512))

    def test_endpoint_lower_survives_bent_multileg_rest_route(self):
        for a in [(1, 0), (2, 3), (-3, 2), (0, 0)]:
            for b in [(0, 2), (-1, -1), (4, 0), (0, 0)]:
                left = bounds.ticks(sum(x*x for x in a), 4, 2, 512)
                right = bounds.ticks(sum(x*x for x in b), 4, 2, 512)
                direct = bounds.ticks(sum((x+y)**2 for x, y in zip(a, b)), 4, 2, 512)
                self.assertLessEqual(direct, left+right)

    def test_target_is_not_its_own_predecessor(self):
        s = scenario()
        s['tasks'] = s['tasks'][:1]
        jobs = bounds.jobs(s, 512)
        self.assertGreater(jobs[0]['minimum_travel_s'], 0)
        self.assertNotIn(('task', 0), [(r['kind'], r['index']) for r in jobs[0]['origins']])

    def test_distinct_coincident_task_can_give_zero_lower(self):
        s = scenario()
        s['tasks'][1]['position_m'] = s['tasks'][0]['position_m'][:]
        self.assertEqual(bounds.jobs(s, 512)[0]['minimum_travel_s'], 0)

    def test_coincident_initial_site_can_give_zero_lower(self):
        s = scenario()
        s['tasks'][0]['position_m'] = [2, 2]
        self.assertEqual(bounds.jobs(s, 512)[0]['minimum_travel_s'], 0)

    def test_payload_absence_is_not_rescued_by_other_task_site(self):
        s = scenario()
        s['tasks'][0]['payload'] = 'thermal'
        row = bounds.jobs(s, 512)[0]
        self.assertFalse(row['payload_available'])
        self.assertEqual(row['origins'], [])
        self.assertIsNone(row['processing_lower_s'])

    def test_only_compatible_initial_vehicle_sites_enter(self):
        s = scenario()
        s['vehicles'][0]['payloads'] = ['thermal']
        origins = bounds.jobs(s, 512)[0]['origins']
        self.assertEqual([r['index'] for r in origins if r['kind'] == 'vehicle'], [1])

    def test_incompatible_future_task_site_stays_optimistic_origin(self):
        s = scenario()
        s['tasks'][1]['payload'] = 'thermal'
        self.assertIn(('task', 1), [(r['kind'], r['index']) for r in bounds.jobs(s, 512)[0]['origins']])

    def test_backward_recurrence_matches_forward(self):
        s = scenario()
        s['tasks'][1]['arrival_s'] = 8
        primary = bounds.jobs(s, 512)
        secondary = audit.jobs(s, 512)
        self.assertEqual(primary, secondary)
        self.assertEqual(bounds.relaxation(s, primary), audit.relaxation(s, secondary))

    def test_travel_can_close_dwell_only_false_full_feasibility(self):
        s = scenario()
        s['horizon_s'] = 3
        result = bounds.relaxation(s, bounds.jobs(s, 512))
        self.assertLess(result['upper_count'], 2)
        self.assertGreater(result['total_processing_lower_s'], 3)

    def test_release_applies_before_approach(self):
        s = scenario()
        s['tasks'] = s['tasks'][:1]
        s['tasks'][0]['arrival_s'] = 10
        j = bounds.jobs(s, 512)
        self.assertEqual(bounds.relaxation(s, j)['subset_finish_s'][1], 10+j[0]['processing_lower_s'])

    def test_deadline_equality_is_feasible_in_relaxation(self):
        s = scenario()
        s['tasks'] = s['tasks'][:1]
        j = bounds.jobs(s, 512)
        s['tasks'][0]['deadline_s'] = j[0]['processing_lower_s']
        self.assertEqual(bounds.relaxation(s, j)['upper_count'], 1)

    def test_late_deadline_refused_in_relaxation(self):
        s = scenario()
        s['tasks'] = s['tasks'][:1]
        j = bounds.jobs(s, 512)
        s['tasks'][0]['deadline_s'] = j[0]['processing_lower_s']-Q(1, 4)
        self.assertEqual(bounds.relaxation(s, j)['upper_count'], 0)

    def test_localization_loss_is_terminal_cap(self):
        s = scenario()
        s['faults']['localization_loss_s'] = 1
        self.assertEqual(bounds.relaxation(s, bounds.jobs(s, 512))['upper_count'], 0)

    def test_idle_vehicle_hover_reserve_is_charged(self):
        s = scenario()
        s['vehicles'][1]['soc'] = .15
        self.assertEqual(bounds.relaxation(s, bounds.jobs(s, 512))['upper_count'], 0)

    def test_zero_hover_does_not_divide_by_zero(self):
        s = scenario()
        s['hover_w'] = 0
        self.assertEqual(bounds.relaxation(s, bounds.jobs(s, 512))['effective_time_cap_s'], 100)

    def test_priority_does_not_change_count_relaxation(self):
        s = scenario()
        before = bounds.relaxation(s, bounds.jobs(s, 512))
        s['tasks'][0]['priority'] = 999
        self.assertEqual(before, bounds.relaxation(s, bounds.jobs(s, 512)))

    def test_relaxed_feasibility_does_not_check_obstacles(self):
        s = scenario()
        s['obstacles_m'] = [[5, 0, 7, 16]]
        self.assertEqual(bounds.relaxation(s, bounds.jobs(s, 512))['upper_count'], 2)

    def test_selected_parent_audit_api_reconstructs_authored_leg(self):
        s = scenario()
        api = source.audit_api()
        ctx = api.Context(s, Q(4), {'maximum_vertices': 128, 'maximum_leg_ticks': 512}, Counter())
        world = ctx.source.world(s, ctx.positions(ctx.root), 0, s['tasks'][0]['position_m'])
        route = ctx.canonical(world, 0)
        ctx.route(0, {'locations': [-1, -1], 'task_index': 0, 'vehicle_index': 0, 'route': route})
        witness = ctx.witness([[0, 0]])
        self.assertEqual(witness['completed_count'], 1)
        self.assertLessEqual(bounds.jobs(s, 512)[0]['processing_lower_s'], witness['prefix_end_s'])

    def test_duplicate_json_key_refused(self):
        with self.assertRaises(ValueError):
            record.decode(b'{"x":0,"x":1}')


if __name__ == '__main__':
    unittest.main()
