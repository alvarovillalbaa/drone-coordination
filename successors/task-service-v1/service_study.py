"""Complete task-reference matrix; deterministic capture and exact replay."""
import argparse
from fractions import Fraction as Q
import time
import service_records as record
import service_inputs as source
import service_planner as planner

def execute(freeze,settings,state):
    pool=[];lookup={};rows=[];began=time.monotonic()
    def intern(route):
        raw=record.encoded(route)
        if raw not in lookup:lookup[raw]=len(pool);pool.append(route)
        return lookup[raw]
    for s in source.inputs():
        for rule in settings['rules']:
            for spacing in settings['grid_spacings_m']:
                if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('study phase cap')
                state['current']=[s['id'],rule,spacing]
                rows.append({'scenario_id':s['id'],'fleet':len(s['vehicles']),
                             'plan':planner.plan(s,rule,Q(spacing),settings,intern)})
        state['finished_rows']=len(rows);print({'reference_rows':len(rows)},flush=True)
    assert len(rows)==192
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':freeze,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'rows':rows,'route_pool':pool,'source_scenarios':24,'source_maps':12,'planning_rows':192,'retained_task_rows':960,
        'new_independent_maps':0,'new_measurements':0,'native_policy_comparison':False,'native_mission_rerun':False,
        'all_vehicles_hover_for_checked_prefix':True,'physical_validation':False,'operating_authority':'none'}

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256')
    a=p.parse_args();settings=record.checked(a.freeze_sha256);target=record.HERE/'results/study.json';state={}
    try:
        if a.mode=='replay' and record.sha(target)!=a.study_sha256:raise ValueError('external study mismatch')
        result=execute(a.freeze_sha256,settings,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact study replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        path=record.HERE/('results/first-failure-primary-'+a.mode+'.json')
        if not path.exists():record.write(path,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'progress':state})
        raise

if __name__=='__main__':main()
