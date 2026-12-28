"""T2 authored geometry/resource/scheduling controls,not source outcomes."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import record
import search
P={'maximum_vertices':128,'maximum_leg_ticks':512,'maximum_expanded_states_per_case':64,'maximum_route_queries_per_case':256}
def scenario():
    return {'id':'authored','size_m':16,'cell_m':4,'obstacles_m':[],'separation_m':1,'collision_m':.5,
        'speed_m_s':4,'accel_m_s2':2,'horizon_s':100,'faults':{'localization_loss_s':None},'hover_w':1,'move_w_per_m_s2':2,'capacity_wh':100,
        'vehicles':[{'id':'v0','position_m':[2,2],'payloads':['camera'],'soc':1},{'id':'v1','position_m':[14,14],'payloads':['camera'],'soc':1}],
        'tasks':[{'id':'a','position_m':[6,2],'payload':'camera','arrival_s':0,'service_s':1,'deadline_s':100,'priority':1},
                 {'id':'b','position_m':[10,2],'payload':'camera','arrival_s':0,'service_s':1,'deadline_s':100,'priority':1}]}
def context(s=None,p=None): return search.Context(s or scenario(),Q(4),p or P,[])
class Cardinality(unittest.TestCase):
    def test_two_tasks_attained_and_proved(self):
        result,_=search.solve(context(),[]); self.assertEqual((result['attained_count'],result['certified_upper_count']),(2,2))
    def test_full_seed_needs_no_expansion(self):
        c=context(); result,tree=search.solve(c,[(0,0),(1,0)])
        self.assertEqual(result['search_expanded_states'],0); self.assertEqual(tree['kind'],'BOUND')
    def test_zero_state_budget_is_an_open_bound(self):
        result,tree=search.solve(context(p={**P,'maximum_expanded_states_per_case':0}),[])
        self.assertEqual((result['attained_count'],result['certified_upper_count']),(0,2)); self.assertEqual(tree['reason'],'STATE_BUDGET')
    def test_zero_route_budget_is_an_open_bound(self):
        result,tree=search.solve(context(p={**P,'maximum_route_queries_per_case':0}),[])
        self.assertEqual(result['count_status'],'BOUND_GAP_OPEN'); self.assertEqual(tree['reason'],'ROUTE_BUDGET')
    def test_release_after_cutoff_excluded(self):
        s=scenario()
        for t in s['tasks']: t['arrival_s']=101
        self.assertEqual(context(s).bound(search.initial(s))['upper_count'],0)
    def test_payload_absence_excluded(self):
        s=scenario()
        for t in s['tasks']: t['payload']='thermal'
        self.assertEqual(context(s).bound(search.initial(s))['upper_count'],0)
    def test_static_goal_obstruction_excluded(self):
        s=scenario(); s['obstacles_m']=[[5,1,7,3]]
        self.assertEqual(context(s).bound(search.initial(s))['upper_count'],1)
    def test_idle_vehicle_reserve_limits_every_service(self):
        s=scenario(); s['vehicles'][1]['soc']=.15
        self.assertEqual(context(s).bound(search.initial(s))['upper_count'],0)
    def test_serial_dwell_deadlines_limit_cardinality(self):
        s=scenario()
        for t in s['tasks']: t['service_s']=2; t['deadline_s']=3
        self.assertEqual(context(s).bound(search.initial(s))['upper_count'],1)
    def test_voluntary_future_wait_is_charged_to_all(self):
        s=scenario(); s['tasks']=s['tasks'][:1]; s['tasks'][0]['position_m']=[2,2]; s['tasks'][0]['arrival_s']=10
        w=context(s).witness([(0,0)])
        self.assertEqual(w['events'][0]['start_s'],10)
        self.assertEqual([v['energy_wh'] for v in w['vehicles']],[Q(11,3600)]*2)
    def test_duplicate_service_rejected(self):
        with self.assertRaises(ValueError): context().witness([(0,0),(0,0)])
    def test_deadline_equality_is_accepted(self):
        s=scenario(); c=context(s); _,child,_=c.action(c.root,0,0); s['tasks'][0]['deadline_s']=child[2]
        c=context(s); self.assertIsNotNone(c.action(c.root,0,0)[1])
    def test_late_finish_is_rejected(self):
        s=scenario(); c=context(s); _,child,_=c.action(c.root,0,0); s['tasks'][0]['deadline_s']=child[2]-Q(1,4)
        c=context(s); self.assertIsNone(c.action(c.root,0,0)[1])
    def test_partial_completion_time_is_null(self):
        w=context().witness([(0,0)]); self.assertIsNone(w['completion_time_s']); self.assertEqual(w['status'],'PARTIAL')
    def test_source_priority_does_not_change_count_objective(self):
        s=scenario(); s['tasks'][0]['priority']=1000
        self.assertEqual(search.solve(context(s),[])[0]['attained_count'],2)
    def test_backward_bound_matches_forward_on_prefix(self):
        s=scenario(); c=context(s); other=audit.Context(s,Q(4),P,Counter()); _,child,_=c.action(c.root,0,0)
        self.assertEqual(record.pack(c.bound(child)),record.pack(other.bound(child)))
    def test_orientation_bfs_rebuilds_direct_route(self):
        c=context(); ri=c.route(c.root,0,0); other=audit.Context(c.s,Q(4),P,Counter()); other.route(ri,c.catalogue[ri])
        self.assertEqual(other.routes[ri],c.catalogue[ri]['route'])
    def test_orientation_bfs_rebuilds_detour(self):
        s=scenario(); s['obstacles_m']=[[5,0,7,4]]; c=context(s); ri=c.route(c.root,1,0)
        other=audit.Context(s,Q(4),P,Counter()); other.route(ri,c.catalogue[ri]); self.assertTrue(other.routes[ri]['reachable'])
    def test_relaxed_bound_does_not_claim_route_feasibility(self):
        s=scenario(); s['obstacles_m']=[[7,0,9,16]]; s['tasks']=s['tasks'][1:]
        c=context(s); self.assertEqual(c.bound(c.root)['upper_count'],1)
        # Both vehicles exist on opposite sides,so only payload on the left is allowed.
        s['vehicles'][1]['payloads']=['thermal']; c=context(s)
        self.assertEqual(search.solve(c,[])[0]['attained_count'],0)
    def test_strict_json_duplicate_rejected(self):
        with self.assertRaises(ValueError): record.decode(b'{"x":0,"x":1}')
if __name__=='__main__': unittest.main()
