"""Exclusive full endpoint-planning matrix and exact replay."""
import argparse
from fractions import Fraction as Q
import time
import routed_records as record
import routed_inputs as source
import roadmap


def execute(freeze,settings,state):
    cases,outcomes,timings,configs,nominal,parent=source.inputs();began=time.monotonic()
    for s in cases:
        for arm in source.parent_inputs.parent_source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('planning phase cap')
            state['current']={'scenario_id':s['id'],'arm':arm};old=parent[s['id'],arm]
            world,context=source.case(s,arm,outcomes,timings,configs,nominal,old)
            plans=[roadmap.plan(world,Q(spacing),settings) for spacing in settings['grid_spacings_m']]
            if plans[0]['status']=='PLANNED' and plans[1]['status']!='PLANNED':raise AssertionError('nested fine grid lost coarse plan')
            state['rows'].append({'scenario_id':s['id'],'arm':arm,'map_seed':s['seed'],'fleet':len(s['vehicles']),
                **context,'world':record.packed_world(world),'source_geometry_status':source.prior_status(old),'plans':plans})
            state['current']=None
        print({'source_slots_processed':len(state['rows']),'phase':'primary'},flush=True)
    assert len(state['rows'])==96 and sum(len(r['plans']) for r in state['rows'])==192
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':freeze,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'rows':state['rows'],'source_slots':96,'planning_rows':192,'source_maps':12,'new_independent_maps':0,'new_measurements':0,
        'only_source_endpoints_preserved':True,'native_mission_rerun':False,'task_service_or_energy_requalified':False,
        'physical_validation':False,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256');a=p.parse_args();settings=record.checked(a.freeze_sha256);target=record.HERE/'results/study.json'
    state={'rows':[],'current':None}
    try:
        if a.mode=='replay' and record.sha(target)!=a.study_sha256:raise ValueError('external study mismatch')
        result=execute(a.freeze_sha256,settings,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact planning replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        path=record.HERE/('results/first-failure-primary-'+a.mode+'.json')
        if not path.exists():record.write(path,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256,'partial_state':state})
        raise


if __name__=='__main__':main()
