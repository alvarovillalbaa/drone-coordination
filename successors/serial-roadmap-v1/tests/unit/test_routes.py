from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import roadmap as p
import route_audit as a
import routed_records as r

SETTINGS={'maximum_vertices':128,'maximum_route_queries':1024,'maximum_leg_ticks':512}
def point(x):return tuple(map(Q,x))
def rectangle(x):return tuple(map(Q,x))
def world(starts=((1,1),(9,1)),goals=((1,9),(9,9)),boxes=()):
    return {'starts':list(map(point,starts)),'goals':list(map(point,goals)),'rectangles':list(map(rectangle,boxes)),
        'fence':(Q(0),Q(10)),'separation':Q(1),'collision':Q(1,2),'speed_cap':Q(2),'acceleration_cap':Q(1),
        'grid_anchor':Q(1),'world_size':Q(10),'source_horizon':Q(80)}


class GeometryTests(unittest.TestCase):
    def test_crossing_box(self):
        x,y,z=point((0,2)),point((4,2)),rectangle((1,1,3,3));self.assertTrue(p.intersects(x,y,z));self.assertTrue(a.rectangle_intersects(x,y,z))
    def test_corner_touch(self):
        x,y,z=point((0,0)),point((1,1)),rectangle((1,1,3,3));self.assertTrue(p.intersects(x,y,z));self.assertTrue(a.rectangle_intersects(x,y,z))
    def test_parallel_outside(self):
        x,y,z=point((0,0)),point((4,0)),rectangle((1,1,3,3));self.assertFalse(p.intersects(x,y,z));self.assertFalse(a.rectangle_intersects(x,y,z))
    def test_degenerate_point_inside(self):
        x,z=point((2,2)),rectangle((1,1,3,3));self.assertTrue(p.intersects(x,x,z));self.assertTrue(a.rectangle_intersects(x,x,z))
    def test_degenerate_point_outside(self):
        x,z=point((0,2)),rectangle((1,1,3,3));self.assertFalse(p.intersects(x,x,z));self.assertFalse(a.rectangle_intersects(x,x,z))
    def test_exact_pair_projection(self):self.assertEqual(a.closest_squared(point((0,0)),point((4,0)),point((2,3))),9)


class EndpointTests(unittest.TestCase):
    def test_outside_endpoint_refused(self):
        w=world(goals=((-1,9),(9,9)));plan=p.plan(w,Q(4),SETTINGS)
        self.assertEqual(plan['status'],'ENDPOINT_INFEASIBLE');a.verify_plan(w,plan,Q(4),SETTINGS,Counter())
    def test_closed_obstacle_endpoint_refused(self):
        w=world(boxes=((1,9,3,10),));self.assertTrue(any(x['kind']=='obstacle' for x in p.endpoint_witnesses(w)))
    def test_separation_endpoint_refused(self):
        w=world(goals=((5,5),(Q(11,2),5)));self.assertTrue(any(x['kind']=='separation' for x in p.endpoint_witnesses(w)))
    def test_fence_equality_allowed(self):
        w=world(starts=((0,0),),goals=((10,10),));self.assertEqual(p.endpoint_witnesses(w),[])
    def test_world_roundtrip(self):
        w=world();self.assertEqual(r.unpacked_world(r.packed_world(w)),w)


class PlanningTests(unittest.TestCase):
    def test_open_plan_independent_audit(self):
        w=world();plan=p.plan(w,Q(4),SETTINGS);self.assertEqual(plan['status'],'PLANNED');a.verify_plan(w,plan,Q(4),SETTINGS,Counter())
    def test_obstacle_detour(self):
        w=world(starts=((1,1),),goals=((9,1),),boxes=((4,0,6,6),));plan=p.plan(w,Q(4),SETTINGS)
        self.assertEqual(plan['status'],'PLANNED');self.assertGreater(len(plan['moves'][0]['path']),2);a.verify_plan(w,plan,Q(4),SETTINGS,Counter())
    def test_closed_graph_cut(self):
        w=world(starts=((1,1),),goals=((9,1),),boxes=((4,0,6,10),));plan=p.plan(w,Q(2),SETTINGS)
        self.assertEqual(plan['status'],'NO_SERIAL_ROADMAP');a.verify_plan(w,plan,Q(2),SETTINGS,Counter())
    def test_swap_is_serial_family_failure(self):
        w=world(goals=((9,1),(1,1)));plan=p.plan(w,Q(2),SETTINGS)
        self.assertEqual(plan['status'],'NO_SERIAL_ROADMAP');self.assertEqual(p.endpoint_witnesses(w),[]);a.verify_plan(w,plan,Q(2),SETTINGS,Counter())
    def test_square_can_refuse_safe_circle_endpoints(self):
        w=world(starts=((1,1),(2,2)));plan=p.plan(w,Q(2),SETTINGS)
        self.assertEqual(p.endpoint_witnesses(w),[]);self.assertEqual(plan['status'],'NO_SERIAL_ROADMAP');a.verify_plan(w,plan,Q(2),SETTINGS,Counter())
    def test_nested_grid_existence(self):
        w=world(starts=((1,1),),goals=((9,1),),boxes=((4,0,6,6),))
        self.assertEqual([p.plan(w,Q(s),SETTINGS)['status'] for s in (4,2)],['PLANNED','PLANNED'])
    def test_zero_motion_consumes_no_leg(self):
        w=world(goals=((1,1),(9,1)));plan=p.plan(w,Q(4),SETTINGS)
        self.assertEqual(plan['legs'],[]);self.assertEqual(plan['arrival_time_s'],'0');a.verify_plan(w,plan,Q(4),SETTINGS,Counter())
    def test_invalid_spacing_refused(self):
        with self.assertRaises(ValueError):p.grid(world(),Q(0))


class TimingTests(unittest.TestCase):
    def test_acceleration_dominates(self):self.assertEqual(p.minimum_ticks(Q(1),Q(1),Q(1),512),10)
    def test_speed_dominates(self):self.assertEqual(p.minimum_ticks(Q(100),Q(1),Q(100),512),60)
    def test_zero_leg(self):self.assertEqual(p.minimum_ticks(Q(0),Q(1),Q(1),512),0)
    def test_duration_cap(self):
        with self.assertRaises(ValueError):p.minimum_ticks(Q(1),Q(1),Q(1),1)
    def test_bad_cap(self):
        with self.assertRaises(ValueError):p.minimum_ticks(Q(1),Q(0),Q(1),512)
    def test_horizon_is_separate(self):
        w=world();w['source_horizon']=Q(1);plan=p.plan(w,Q(4),SETTINGS)
        self.assertEqual(plan['status'],'PLANNED');self.assertFalse(plan['within_source_horizon']);a.verify_plan(w,plan,Q(4),SETTINGS,Counter())


class RefusalTests(unittest.TestCase):
    def setUp(self):self.w=world();self.plan=p.plan(self.w,Q(4),SETTINGS)
    def test_wrong_order_rejected(self):
        bad=deepcopy(self.plan);bad['moves'][1]['vehicle']=bad['moves'][0]['vehicle']
        with self.assertRaises(AssertionError):a.verify_plan(self.w,bad,Q(4),SETTINGS,Counter())
    def test_wrong_tick_rejected(self):
        bad=deepcopy(self.plan);bad['legs'][0]['duration_quarters']=1
        with self.assertRaises(AssertionError):a.verify_plan(self.w,bad,Q(4),SETTINGS,Counter())
    def test_wrong_epoch_rejected(self):
        bad=deepcopy(self.plan);bad['legs'][0]['start_quarter']=1
        with self.assertRaises(AssertionError):a.verify_plan(self.w,bad,Q(4),SETTINGS,Counter())
    def test_missing_endpoint_witness_rejected(self):
        w=world(goals=((-1,9),(9,9)));bad=p.plan(w,Q(4),SETTINGS);bad['endpoint_witnesses']=[]
        with self.assertRaises(AssertionError):a.verify_plan(w,bad,Q(4),SETTINGS,Counter())
    def test_primary_import_guard(self):
        with self.assertRaises(AssertionError):a.independent_process()


if __name__=='__main__':unittest.main()
