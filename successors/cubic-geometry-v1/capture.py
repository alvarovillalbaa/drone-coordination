"""Exclusive complete geometry capture and exact replay of all decisions."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import ledger
import input_tree
import decision_codec as codec
import geometry_kernel as kernel


def execute(freeze,settings,state):
    cases,outcomes,timings,configs,nominal,parent=input_tree.inputs();began=time.monotonic()
    for s in cases:
        for arm in input_tree.parent_source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('capture phase cap')
            frames,context=input_tree.parent_source.parent.replay(s,arm,outcomes,timings,configs,nominal)
            old=parent[s['id'],arm];all_curves=input_tree.build(s,frames,old);fence,rects=input_tree.geometry(s)
            thresholds={m:Q(s[m+'_m']) for m in codec.METRICS[2:]};encoder=codec.Encoder();counts=Counter()
            state['current']={'scenario_id':s['id'],'arm':arm,'encoder':encoder};cache=None
            for query in codec.queries(len(frames),len(s['vehicles'])):
                domain,tick,metric,i,j=query;key=domain,tick
                if key!=cache:
                    curves=[v[tick] for v in all_curves[codec.DOMAINS.index(domain)]];boxes=[kernel.bounds(c) for c in curves];cache=key
                if metric=='geofence':result=kernel.geofence(curves[i],boxes[i],fence,settings,counts)
                elif metric=='obstacle':result=kernel.obstacles(curves[i],boxes[i],rects,settings,counts)
                else:result=kernel.pair(curves[i],curves[j],boxes[i],boxes[j],thresholds[metric],settings,counts)
                encoder.add(*result)
            tape=encoder.result();stats,transitions=codec.summarize(tape,len(frames),len(s['vehicles']))
            row={'scenario_id':s['id'],'arm':arm,'map_seed':s['seed'],'fleet':len(s['vehicles']),'steps':len(frames),
                'status':'COMPLETED',**context,'parent_fleet_dilation_lower':old['fleet_dilation_lower'],
                'parent_fleet_dilation_upper':old['fleet_dilation_upper'],'decision_tape':tape,'counts':stats,'transitions':transitions,
                'primary_work':dict(counts),'obstacles':len(rects)}
            state['rows'].append(row);state['current']=None
        print({'slots_processed':len(state['rows']),'phase':'primary'},flush=True)
    assert len(state['rows'])==96 and sum(r['decision_tape']['entries'] for r in state['rows'])==599040
    return {'status':'PASS','version':ledger.VERSION,'freeze_sha256':freeze,'source_binding_sha256':ledger.sha(ledger.HERE/'source-binding.json'),
        'rows':state['rows'],'scheduled_slots':96,'query_decisions':599040,'new_independent_maps':0,'source_maps':12,
        'new_measurements':0,'physical_validation':False,'operating_authority':'none',
        'common_uniform_retiming_preserves_static_geometry':True,'native_mission_rerun_on_reference':False,
        'tracking_error_or_physical_body_coverage':False,'task_schedule_or_energy_requalified':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256');a=p.parse_args();settings=ledger.checked(a.freeze_sha256);target=ledger.HERE/'results/study.json'
    state={'rows':[],'current':None}
    try:
        if a.mode=='replay' and ledger.sha(target)!=a.study_sha256:raise ValueError('external study mismatch')
        report=execute(a.freeze_sha256,settings,state);ledger.checked(a.freeze_sha256)
        if a.mode=='capture':ledger.write(target,report)
        elif target.read_bytes()!=ledger.encoded(report):raise AssertionError('exact study replay differs')
        print({'status':'PASS','sha256':ledger.sha(target)})
    except Exception as e:
        current=state['current']
        if current is not None:current={k:v.result() if k=='encoder' else v for k,v in current.items()}
        failure=ledger.HERE/('results/first-failure-primary-'+a.mode+'.json')
        if not failure.exists():ledger.write(failure,{'status':'FAIL','type':type(e).__name__,'reason':str(e),
            'freeze_sha256':a.freeze_sha256,'completed_rows':state['rows'],'incomplete_slot':current})
        raise


if __name__=='__main__':main()
