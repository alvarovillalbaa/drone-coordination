"""Supplement exact terminal-reserve equality without changing frozen code."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/task-service-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import service_records as record
import service_planner as primary
import service_audit as audit
FREEZE='ab442316a5fc6cc905ab52e2cd2f556322dc262996f4798f1308e9dbf2bf4857'

def main():
    settings=record.checked(FREEZE)
    s={'size_m':48.,'cell_m':8.,'obstacles_m':[],'separation_m':2.5,'collision_m':1.,'speed_m_s':5.,'accel_m_s2':2.,
        'horizon_s':80.,'faults':{'localization_loss_s':None},'hover_w':225.,'move_w_per_m_s2':2.,'capacity_wh':1.,
        'vehicles':[{'id':'v000','position_m':[4.,4.],'soc':.2125,'payloads':['camera']},
                    {'id':'v001','position_m':[44.,44.],'soc':.2125,'payloads':['camera']}],
        'tasks':[{'id':'t000','position_m':[4.,4.],'arrival_s':0.,'deadline_s':60.,'service_s':1.,'payload':'camera','priority':1.}]}
    assert Q(.2125)-Q(.15)==Q(1,16) and Q(225)/3600==Q(1,16)
    checks=[]
    for name,dt,status in [('exact_equal',Q(1),'COMPLETE'),('one_binary64_step_over',Q.from_float(1.+2**-52),'PARTIAL'),
                           ('one_binary64_step_under',Q.from_float(1.-2**-53),'COMPLETE')]:
        case=deepcopy(s);case['tasks'][0]['service_s']=float(dt);pool=[]
        def intern(r):pool.append(r);return len(pool)-1
        plan=primary.plan(case,'task_id',Q(8),settings,intern)
        audit.verify(case,plan,pool,Q(8),'task_id',settings,Counter());assert plan['status']==status
        if name=='exact_equal':assert all(Q(v['energy_wh'])==Q(v['usable_to_reserve_wh'])==Q(1,16) for v in plan['vehicles'])
        checks.append({'control':name,'duration_s':str(dt),'expected_status':status,'actual_status':plan['status']})
    result={'status':'PASS','freeze_sha256':FREEZE,'checks':checks,'exact_equality_wh':'1/16',
        'scope':'Supplemental constructed boundary controls;not new source cases or matrix outcomes.',
        'frozen_test_20_note':'Its float arithmetic produces a near-equality admission control;this separate exact fixture supplies literal equality proof.',
        'primary_and_audit_both_imported_for_this_control':True,'scientific_audit_process_independence_unchanged':True}
    record.write(OUT/'task-service-boundary-controls.json',result);print({'status':'PASS','boundary_controls':3})

if __name__=='__main__':main()
