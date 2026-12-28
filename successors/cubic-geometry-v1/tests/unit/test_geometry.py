from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import ledger
import decision_codec as codec
import geometry_kernel as primary
import independent as audit

SETTINGS={'maximum_depth':8,'maximum_nodes_per_query':1024}


def constant(x,y=0):return [(Q(x),Q(y))]+[(Q(0),Q(0))]*3
def line(x,v,y=0):return [(Q(x),Q(y)),(Q(v),Q(0)),(Q(0),Q(0)),(Q(0),Q(0))]
def tangent():return [(Q(1,9),Q(0)),(Q(-2,3),Q(0)),(Q(1),Q(0)),(Q(0),Q(0))]


class PolynomialControls(unittest.TestCase):
    def test_zero_nonnegative(self):self.assertTrue(audit.nonnegative([Q(0)],Counter()))
    def test_positive_constant(self):self.assertTrue(audit.nonnegative([Q(3)],Counter()))
    def test_negative_constant(self):self.assertFalse(audit.nonnegative([Q(-1)],Counter()))
    def test_irrational_even_roots(self):
        self.assertTrue(audit.nonnegative([Q(1,9),Q(0),Q(-2,3),Q(0),Q(1)],Counter()))
    def test_two_odd_roots_reject(self):
        self.assertFalse(audit.nonnegative([Q(2,9),Q(-1),Q(1)],Counter()))
    def test_endpoint_roots_allowed(self):self.assertTrue(audit.nonnegative([Q(0),Q(1),Q(-1)],Counter()))
    def test_endpoint_roots_negative_inside(self):self.assertFalse(audit.nonnegative([Q(0),Q(-1),Q(1)],Counter()))
    def test_mixed_multiplicities(self):
        p=audit.multiply([Q(1,9),Q(-2,3),Q(1)],[Q(-1,2),Q(1)])
        self.assertEqual(audit.count_open_roots(audit.odd_part(p,Counter()),Counter()),1)
    def test_subdivision_cap_withholds(self):
        status,u=primary.nonnegative([Q(1,9),Q(-2,3),Q(1)],dict(SETTINGS,maximum_nodes_per_query=1),Counter())
        self.assertEqual((status,u),('UNRESOLVED',None))


class PairAndFenceControls(unittest.TestCase):
    def test_strict_pair_equality_is_clear(self):
        c,d=constant(0),constant(1)
        self.assertEqual(primary.pair(c,d,primary.bounds(c),primary.bounds(d),Q(1),SETTINGS,Counter()),('CLEAR',None))
    def test_crossing_point_retained(self):
        c,d=line(-2,4),constant(0)
        status,u=primary.pair(c,d,primary.bounds(c),primary.bounds(d),Q(1,2),SETTINGS,Counter())
        self.assertEqual(status,'VIOLATION');self.assertLess(sum((a-b)**2 for a,b in zip(audit.point(c,u),audit.point(d,u))),Q(1,4))
    def test_fence_boundary_allowed(self):
        c=constant(0);self.assertEqual(primary.geofence(c,primary.bounds(c),(Q(0),Q(1)),SETTINGS,Counter()),('CLEAR',None))
    def test_fence_excursion_detected(self):
        c=line(Q(1,2),1);status,u=primary.geofence(c,primary.bounds(c),(Q(0),Q(1)),SETTINGS,Counter())
        self.assertEqual(status,'VIOLATION');self.assertGreater(audit.point(c,u)[0],1)
    def test_false_pair_clear_rejected(self):
        c,d=line(-2,4),constant(0);counts=Counter();boxes=[audit.bounds(v,counts) for v in [c,d]]
        with self.assertRaises(AssertionError):audit.verify(('cubic_reference',0,'collision',0,1),'CLEAR',None,[c,d],boxes,(-10,10),[],{'collision':Q(1)},counts)
    def test_squared_distance_interpolation(self):
        c,d=tangent(),line(2,-1);p=audit.pair_polynomial(c,d,Q(1,3),Counter())
        for u in [Q(1,7),Q(2,9),Q(1)]:
            self.assertEqual(audit.roots.evaluate(p,u),sum((a-b)**2 for a,b in zip(audit.point(c,u),audit.point(d,u)))-Q(1,9))


class ClosedObstacleControls(unittest.TestCase):
    def test_boundary_is_forbidden(self):
        c=constant(0);r=(Q(-1),Q(-1),Q(0),Q(1))
        self.assertEqual(primary.obstacles(c,primary.bounds(c),[r],SETTINGS,Counter()),('VIOLATION',Q(0)))
    def test_strict_axis_gap_is_clear(self):
        c=constant(2);r=(Q(-1),Q(-1),Q(0),Q(1))
        self.assertEqual(primary.obstacles(c,primary.bounds(c),[r],SETTINGS,Counter()),('CLEAR',None))
    def test_nondyadic_tangency_withheld(self):
        c=tangent();r=(Q(-1),Q(-1),Q(0),Q(1))
        self.assertEqual(primary.obstacles(c,primary.bounds(c),[r],SETTINGS,Counter()),('UNRESOLVED',None))
    def test_tangency_false_clear_rejected(self):
        c=tangent();r=(Q(-1),Q(-1),Q(0),Q(1));counts=Counter()
        self.assertFalse(audit.avoid_box(c,audit.bounds(c,counts),r,counts))
    def test_obstacle_union_keeps_violation(self):
        c=tangent();rects=[(Q(-1),Q(-1),Q(0),Q(1)),(Q(0),Q(-1),Q(2),Q(1))]
        self.assertEqual(primary.obstacles(c,primary.bounds(c),rects,SETTINGS,Counter())[0],'VIOLATION')
    def test_empty_union_clear(self):
        c=constant(0);self.assertEqual(primary.obstacles(c,primary.bounds(c),[],SETTINGS,Counter()),('CLEAR',None))
    def test_independent_boundary_partition_clear(self):
        c=line(-2,4,2);r=(Q(-1),Q(-1),Q(1),Q(1));counts=Counter()
        self.assertTrue(audit.avoid_box(c,audit.bounds(c,counts),r,counts))


class CodecControls(unittest.TestCase):
    def test_roundtrip_and_interning(self):
        e=codec.Encoder()
        for status,u in [('CLEAR',None),('UNRESOLVED',None),('VIOLATION',Q(1,3)),('VIOLATION',Q(1,3))]:e.add(status,u)
        self.assertEqual(list(codec.decode(e.result())),[('CLEAR',None),('UNRESOLVED',None),('VIOLATION',Q(1,3)),('VIOLATION',Q(1,3))])
        self.assertEqual(len(e.result()['witness_u_pool']),1)
    def test_truncation_rejected(self):
        e=codec.Encoder();e.add('CLEAR');r=e.result();r['entries']=2
        with self.assertRaises(ValueError):list(codec.decode(r))
    def test_noncanonical_witness_refused(self):
        e=codec.Encoder();e.add('VIOLATION',Q(1,2));r=e.result();r['witness_u_pool']=['2/4']
        with self.assertRaises(ValueError):list(codec.decode(r))
    def test_query_shape_and_transitions(self):
        order=list(codec.queries(1,2));self.assertEqual(len(order),12)
        e=codec.Encoder()
        for _ in order:e.add('CLEAR')
        counts,transitions=codec.summarize(e.result(),1,2)
        self.assertEqual(transitions['geofence']['CLEAR->CLEAR'],2);self.assertEqual(transitions['collision']['CLEAR->CLEAR'],1)
    def test_complete_query_count(self):self.assertEqual(len(list(codec.queries(80,2)))*48+len(list(codec.queries(80,8)))*48,599040)
    def test_primary_module_guard(self):
        with self.assertRaises(AssertionError):audit.independent_process()


if __name__=='__main__':unittest.main()
