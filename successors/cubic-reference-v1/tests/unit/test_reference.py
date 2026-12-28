from copy import deepcopy
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import record
import kernel as k
import audit as a
study=record.module('_cubic_test_study',record.HERE/'study.py')

SETTINGS={'speed_squared_absolute_width':'1/10000000000','speed_squared_relative_width':'1/100000000',
    'maximum_depth':48,'maximum_refinements_per_vehicle':20000}


def curve():return k.curve((Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(0)),(Q(0),Q(0)),Q(1))


class HermiteTests(unittest.TestCase):
    def test_positions(self):
        c=curve()
        self.assertEqual([k.evaluate([v[i] for v in c],Q(1)) for i in range(2)],[1,0])
        self.assertEqual(c[0],(0,0))
    def test_derivatives(self):
        v=k.velocity(curve(),Q(1));self.assertEqual(v[0],(0,0));self.assertEqual(tuple(sum(x[i] for x in v) for i in range(2)),(0,0))
    def test_stopped_constant(self):
        c=k.curve((Q(3),Q(2)),(Q(3),Q(2)),(Q(0),Q(0)),(Q(0),Q(0)),Q(1,2))
        self.assertTrue(all(x==0 for v in c[1:] for x in v))
    def test_independent_constraint_solve(self):
        c=k.curve((Q(1),Q(2)),(Q(5),Q(-1)),(Q(2),Q(-3)),(Q(-1),Q(2)),Q(1,4))
        for i in range(2):self.assertEqual(a.solve_axis(c[0][i],(5,-1)[i],(2,-3)[i],(-1,2)[i],Q(1,4)),[v[i] for v in c])
    def test_adjacent_C1(self):
        first=k.curve((Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(0)),(Q(2),Q(1)),Q(1))
        second=k.curve((Q(1),Q(0)),(Q(3),Q(1)),(Q(2),Q(1)),(Q(0),Q(0)),Q(1))
        v=k.velocity(first,Q(1));self.assertEqual(tuple(sum(x[i] for x in v) for i in range(2)),k.velocity(second,Q(1))[0])
    def test_acceleration_endpoint_maximum(self):self.assertEqual(k.acceleration(curve(),Q(1)),[36,36])
    def test_quartic_from_five_samples(self):
        v=k.velocity(curve(),Q(1));self.assertEqual(k.squared(v),a.squared_from_samples(v))


class PeakTests(unittest.TestCase):
    def test_constant_speed(self):
        r=k.peak([[Q(4),Q(0),Q(0),Q(0),Q(0)]],SETTINGS);self.assertEqual(r['speed_squared_lower'],r['speed_squared_upper']);self.assertEqual(r['refinements'],0)
    def test_interior_speed_peak(self):
        r=k.peak([k.squared(k.velocity(curve(),Q(1)))],SETTINGS)
        self.assertLessEqual(Q(r['speed_squared_lower']),Q(9,4));self.assertGreaterEqual(Q(r['speed_squared_upper']),Q(9,4))
    def test_endpoint_peak(self):
        r=k.peak([[Q(0),Q(0),Q(1),Q(0),Q(0)]],SETTINGS);self.assertEqual(Q(r['speed_squared_lower']),1);self.assertEqual(Q(r['speed_squared_upper']),1)
    def test_cover_partitions_unit_interval(self):
        r=k.peak([k.squared(k.velocity(curve(),Q(1)))],SETTINGS);x=Q(0)
        for d,j in r['cover'][0]:self.assertEqual(Q(j,1<<d),x);x=Q(j+1,1<<d)
        self.assertEqual(x,1)
    def test_refinement_cap(self):
        s=dict(SETTINGS,maximum_refinements_per_vehicle=0)
        with self.assertRaises(ValueError):k.peak([k.squared(k.velocity(curve(),Q(1)))],s)
    def test_depth_cap(self):
        s=dict(SETTINGS,maximum_depth=0)
        with self.assertRaises(ValueError):k.peak([k.squared(k.velocity(curve(),Q(1)))],s)
    def test_forged_upper_rejected_by_sturm(self):
        v=k.velocity(curve(),Q(1))
        with self.assertRaises(AssertionError):a.upper_check(v,a.squared_from_samples(v),Q(2),Counter())
    def test_vector_hull_upper(self):
        counts=Counter();v=[(Q(2),Q(0)),(Q(0),Q(0)),(Q(0),Q(0))]
        a.upper_check(v,a.squared_from_samples(v),Q(4),counts);self.assertEqual(counts['quadratic_vector_hull_covers'],1)


class DilationTests(unittest.TestCase):
    def test_exact_fourth_root(self):self.assertEqual(record.fourth_root(Q(81)),3)
    def test_rational_fourth_root_enclosed(self):
        lo,hi=record.fourth_root(Q(2)),record.fourth_root(Q(2),upper=True)
        self.assertLessEqual(lo**4,2);self.assertGreaterEqual(hi**4,2);self.assertLessEqual(hi-lo,Q(1,1<<64))
    def test_negative_refused(self):
        with self.assertRaises(ValueError):record.fourth_root(Q(-1))
    def test_speed_limited(self):
        r=record.dilation(Q(9),Q(9),Q(1),Q(1),Q(1));self.assertEqual(Q(r['uniform_dilation_lower']),3);self.assertEqual(Q(r['uniform_dilation_upper']),3)
    def test_acceleration_limited(self):
        r=record.dilation(Q(9,4),Q(9,4),Q(36),Q(1),Q(1));self.assertLessEqual(Q(r['uniform_dilation_lower'])**2,6);self.assertGreaterEqual(Q(r['uniform_dilation_upper'])**2,6)
    def test_zero_motion(self):self.assertEqual(record.dilation(Q(0),Q(0),Q(0),Q(1),Q(1))['uniform_dilation_upper'],'1')
    def test_invalid_caps_refused(self):
        with self.assertRaises(ValueError):record.dilation(Q(1),Q(1),Q(1),Q(0),Q(1))


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h={'vehicle_index':0,'positions':[(Q(0),Q(0)),(Q(1),Q(0))],'tangents':[(Q(0),Q(0))]*2,
            'source_curves':[((Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(0)))],'modes':['active'],
            'native_velocity_jumps_nonzero':0,'native_max_velocity_jump_squared':'0','native_max_endpoint_closure_squared':'0'}
        cls.s={'speed_m_s':2,'accel_m_s2':7};cls.r=study.measure(cls.h,Q(1),cls.s,SETTINGS)
    def test_complete_tiny_history(self):
        counts=Counter();a.inspect(self.h,self.r,Q(1),self.s,SETTINGS,counts);self.assertEqual(counts['cubic_segments'],1)
    def test_wrong_acceleration_rejected(self):
        r=deepcopy(self.r);r['acceleration_squared_peak']='35'
        with self.assertRaises(AssertionError):a.inspect(self.h,r,Q(1),self.s,SETTINGS,Counter())
    def test_missing_cover_rejected(self):
        r=deepcopy(self.r);r['cover'][0]=[]
        with self.assertRaises(AssertionError):a.inspect(self.h,r,Q(1),self.s,SETTINGS,Counter())


if __name__=='__main__':unittest.main()
