"""Analytic controls, resource boundaries and forged reference refusals."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

STAGE=Path(__file__).resolve().parents[2];sys.path.insert(0,str(STAGE))
import service_records as record
import service_planner as primary
import service_audit as audit
import service_inputs as source

SETTINGS=record.load(STAGE/'protocol.json')

def fixture():
    return {'size_m':48.,'cell_m':8.,'obstacles_m':[],'separation_m':2.5,'collision_m':1.,'speed_m_s':5.,'accel_m_s2':2.,
        'horizon_s':80.,'faults':{'localization_loss_s':None},'hover_w':180.,'move_w_per_m_s2':2.,'capacity_wh':20.,
        'vehicles':[{'id':'v000','position_m':[4.,4.],'soc':1.,'payloads':['camera']},
                    {'id':'v001','position_m':[44.,44.],'soc':1.,'payloads':['camera']}],
        'tasks':[{'id':'t000','position_m':[12.,4.],'arrival_s':0.,'deadline_s':60.,'service_s':2.,'payload':'camera','priority':1.}]}

def run(s=None,rule='task_id',spacing=Q(8)):
    s=s or fixture();pool=[];lookup={}
    def intern(r):
        key=record.encoded(r)
        if key not in lookup:lookup[key]=len(pool);pool.append(r)
        return lookup[key]
    plan=primary.plan(s,rule,spacing,SETTINGS,intern)
    audit.verify(s,plan,pool,spacing,rule,SETTINGS,Counter())
    return s,plan,pool

class ServiceTests(unittest.TestCase):
    def test_01_leg_grid(self):
        for d in [Q(0),Q(1,1024),Q(8),Q(64)]:
            for v,a in [(Q(5),Q(2)),(Q(1),Q(4))]:
                t,i=audit.leg([d,Q(0)],v,a,512,Counter())
                self.assertEqual(t,Q(primary.roadmap.minimum_ticks(d*d,v,a,512),4))
                self.assertEqual(i,6*d*d/(5*t) if t else 0)
        with self.assertRaises(AssertionError):audit.leg([Q(100),Q(0)],Q(1),Q(4),512,Counter())
        with self.assertRaises(ValueError):primary.roadmap.minimum_ticks(Q(10000),Q(1),Q(4),512)
    def test_02_exact_root(self):
        for x in [Q(0),Q(1,16),Q(1),Q(16),Q(17),Q(81,16)]:
            for n in [2,4]:
                k=audit.ceil_root(x,n);self.assertGreaterEqual(k**n,x)
                if k:self.assertLess((k-1)**n,x)
    def test_03_complete(self):
        _,p,_=run();self.assertEqual(p['status'],'COMPLETE');self.assertIsNotNone(p['completion_time_s'])
    def test_04_idle_hover(self):
        _,p,_=run();self.assertEqual(Q(p['vehicles'][1]['energy_wh']),Q(180)*Q(p['prefix_end_s'])/3600)
    def test_05_payload(self):
        s=fixture();s['tasks'][0]['payload']='thermal';_,p,_=run(s);self.assertEqual(p['status'],'PARTIAL')
        self.assertTrue(all(c[3]==2 for c in p['events'][0]['candidates']))
    def test_06_deadline(self):
        s=fixture();s['tasks'][0]['deadline_s']=1.;_,p,_=run(s);self.assertEqual(p['status'],'PARTIAL')
        self.assertTrue(all(c[3]==4 for c in p['events'][0]['candidates']))
    def test_07_wait(self):
        s=fixture();s['tasks'][0]['arrival_s']=12.;_,p,_=run(s);self.assertEqual(p['events'][0]['kind'],'WAIT')
        self.assertEqual(p['events'][0]['end_s'],'12')
    def test_08_cutoff(self):
        s=fixture();s['faults']['localization_loss_s']=2.;_,p,_=run(s);self.assertEqual(p['status'],'PARTIAL')
    def test_09_idle_reserve_blocks_other_mover(self):
        s=fixture();s['vehicles'][1]['soc']=.151;_,p,_=run(s);self.assertEqual(p['status'],'PARTIAL')
        self.assertTrue(all(c[3]==5 for c in p['events'][0]['candidates']))
    def test_10_future_reserve(self):
        s=fixture();s['tasks'][0]['arrival_s']=12.;s['vehicles'][1]['soc']=.151;_,p,_=run(s)
        self.assertEqual(p['events'][0]['reason'],'FLEET_RESERVE_BEFORE_RELEASE')
    def test_11_future_cutoff(self):
        s=fixture();s['tasks'][0]['arrival_s']=12.;s['faults']['localization_loss_s']=5.;_,p,_=run(s)
        self.assertEqual(p['events'][0]['reason'],'CUTOFF_BEFORE_RELEASE')
    def test_12_zero_motion_service(self):
        s=fixture();s['tasks'][0]['position_m']=[4.,4.];_,p,_=run(s)
        self.assertEqual(p['events'][0]['arrival_s'],'0');self.assertEqual(p['prefix_end_s'],'2')
    def test_13_all_tasks_retained(self):
        s=fixture();s['tasks'][0]['payload']='thermal';_,p,_=run(s)
        self.assertEqual(p['tasks'],[{'task_index':0,'vehicle_index':None,'finish_s':None}])
    def test_14_bound(self):
        s=fixture();s['tasks'][0]['arrival_s']=12.;s['vehicles'][1]['soc']=.151;_,p,_=run(s)
        self.assertTrue(p['all_active_serial_full_service_necessary_bound_failed'])
    def test_15_priority(self):
        s=fixture();other=deepcopy(s['tasks'][0]);other.update(id='t001',priority=3.,position_m=[20.,4.]);s['tasks'].append(other)
        self.assertEqual(run(s,'highest_priority')[1]['events'][0]['chosen'][0],1)
        self.assertEqual(run(s,'task_id')[1]['events'][0]['chosen'][0],0)
    def test_16_multiple_tasks_one_vehicle(self):
        s=fixture();s['vehicles'][1]['payloads']=[];other=deepcopy(s['tasks'][0]);other.update(id='t001',position_m=[20.,4.]);s['tasks'].append(other)
        _,p,_=run(s);self.assertEqual([t['vehicle_index'] for t in p['tasks']],[0,0])
    def test_17_closed_obstacle(self):
        s=fixture();s['obstacles_m']=[[10.,3.,14.,5.]];_,p,_=run(s);self.assertEqual(p['status'],'PARTIAL')
    def test_18_occupied_target(self):
        s=fixture();s['tasks'][0]['position_m']=[44.,44.];s['vehicles'][1]['payloads']=[]
        _,p,_=run(s);self.assertEqual(p['events'][0]['candidates'][0][3],3)
    def test_19_detour(self):
        s=fixture();s['tasks'][0]['position_m']=[36.,4.];s['obstacles_m']=[[18.,1.,22.,8.]]
        _,p,pool=run(s);r=pool[p['events'][0]['candidates'][0][2]];self.assertGreater(len(r['path']),2)
    def test_20_reserve_equality(self):
        s=fixture();s['tasks'][0]['position_m']=[4.,4.];s['move_w_per_m_s2']=0.;s['hover_w']=36.;s['capacity_wh']=1.
        s['vehicles'][1]['soc']=.5;s['tasks'][0]['service_s']=float(Q(.5)-Q(.15))*100
        _,p,_=run(s);self.assertEqual(p['status'],'COMPLETE')
    def reject(self,mutation):
        s,p,pool=run();mutation(p,pool)
        with self.assertRaises((AssertionError,IndexError,KeyError,ValueError)):
            audit.verify(s,p,pool,Q(8),'task_id',SETTINGS,Counter())
    def test_21_missing_candidate(self):self.reject(lambda p,r:p['events'][0]['candidates'].pop())
    def test_22_wrong_selection(self):self.reject(lambda p,r:p['events'][0].update(chosen=[0,1]))
    def test_23_wrong_arrival(self):self.reject(lambda p,r:p['events'][0].update(arrival_s='0'))
    def test_24_missing_dwell(self):self.reject(lambda p,r:p['events'][0].update(finish_s=p['events'][0]['arrival_s']))
    def test_25_energy_erasure(self):self.reject(lambda p,r:p['vehicles'][1].update(energy_wh='0'))
    def test_26_task_erasure(self):self.reject(lambda p,r:p['tasks'].clear())
    def test_27_reason_corruption(self):self.reject(lambda p,r:p['events'][0]['candidates'][0].__setitem__(3,5))
    def test_28_route_corruption(self):self.reject(lambda p,r:r[p['events'][0]['candidates'][0][2]]['path'].__setitem__(0,0))
    def test_29_partial_promotion(self):
        s=fixture();s['tasks'][0]['payload']='thermal';s,p,pool=run(s);p.update(status='COMPLETE',completion_time_s='0')
        with self.assertRaises(AssertionError):audit.verify(s,p,pool,Q(8),'task_id',SETTINGS,Counter())
    def test_30_strict_json(self):
        for raw in ['{"x":1,"x":2}','{"x":NaN}']:
            with self.assertRaises(ValueError):record.decode(raw)
        with self.assertRaises(ValueError):primary.key('native_auction',{},Q(0),{})

if __name__=='__main__':unittest.main()
