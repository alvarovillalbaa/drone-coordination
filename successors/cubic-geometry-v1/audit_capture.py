"""Separate full tape audit, with all source cases recomputed in place."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import ledger
import input_tree
import decision_codec as codec
import independent


def execute(freeze,settings,study_sha,state):
    independent.independent_process();independent.roots.ROOT_WIDTH=Q(1,1<<settings['audit_root_width_bits'])
    if ledger.sha(ledger.HERE/'results/study.json')!=study_sha:raise ValueError('external study mismatch')
    report=ledger.load(ledger.HERE/'results/study.json');cases,outcomes,timings,configs,nominal,parent=input_tree.inputs()
    assert report['status']=='PASS' and report['version']==ledger.VERSION and report['freeze_sha256']==freeze
    assert report['source_binding_sha256']==ledger.sha(ledger.HERE/'source-binding.json')
    assert report['scheduled_slots']==96 and report['query_decisions']==599040 and report['source_maps']==12
    assert report['new_measurements']==report['new_independent_maps']==0 and report['operating_authority']=='none'
    assert report['physical_validation'] is False and report['common_uniform_retiming_preserves_static_geometry'] is True
    assert report['native_mission_rerun_on_reference'] is False and report['task_schedule_or_energy_requalified'] is False
    assert report['tracking_error_or_physical_body_coverage'] is False
    assert [(r['scenario_id'],r['arm']) for r in report['rows']]==[(s['id'],a) for s in cases for a in input_tree.parent_source.parent.parent.METHODS]
    counts=Counter();index=0;began=time.monotonic()
    for s in cases:
        for arm in input_tree.parent_source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('audit phase cap')
            row=report['rows'][index];index+=1;state.update(slot=index-1,query=0)
            frames,context=input_tree.parent_source.parent.replay(s,arm,outcomes,timings,configs,nominal)
            assert row['status']=='COMPLETED' and row['fleet']==len(s['vehicles']) and row['steps']==len(frames)
            assert row['map_seed']==s['seed'] and row['obstacles']==len(s['obstacles_m'])
            for k,v in context.items():assert row[k]==v
            old=parent[s['id'],arm]
            assert row['parent_fleet_dilation_lower']==old['fleet_dilation_lower'] and row['parent_fleet_dilation_upper']==old['fleet_dilation_upper']
            all_curves=input_tree.build(s,frames,old,independent=True);fence,rects=input_tree.geometry(s)
            thresholds={m:Q(s[m+'_m']) for m in codec.METRICS[2:]};cache=None
            for query,(status,witness) in zip(codec.queries(len(frames),len(s['vehicles'])),codec.decode(row['decision_tape']),strict=True):
                domain,tick,metric,i,j=query;key=domain,tick
                if cache!=key:
                    curves=[v[tick] for v in all_curves[codec.DOMAINS.index(domain)]];boxes=[independent.bounds(c,counts) for c in curves];cache=key
                independent.verify(query,status,witness,curves,boxes,fence,rects,thresholds,counts)
                state['query']+=1;counts['all_query_decisions']+=1
            stats,transitions=codec.summarize(row['decision_tape'],row['steps'],row['fleet'])
            assert stats==row['counts'] and transitions==row['transitions']
        print({'slots_processed':index,'phase':'audit'},flush=True)
    assert counts['all_query_decisions']==599040
    independent.independent_process()
    return {'status':'PASS','version':ledger.VERSION,'freeze_sha256':freeze,'study_sha256':study_sha,'counts':dict(counts),
        'primary_numerical_modules_imported':False,'old_Sturm_backend_reused':True,'shared_source_replay_and_written_geometry':True,
        'all_parent_cubic_hashes_reproduced':480,'formal_proof_checker':False,'physical_validation':False,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args();settings=ledger.checked(a.freeze_sha256)
    target=ledger.HERE/'results/audit.json';state={}
    try:
        if a.mode=='replay' and ledger.sha(target)!=a.audit_sha256:raise ValueError('external audit mismatch')
        result=execute(a.freeze_sha256,settings,a.study_sha256,state);ledger.checked(a.freeze_sha256)
        if a.mode=='capture':ledger.write(target,result)
        elif target.read_bytes()!=ledger.encoded(result):raise AssertionError('exact audit replay differs')
        print({'status':'PASS','sha256':ledger.sha(target)})
    except Exception as e:
        failure=ledger.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not failure.exists():ledger.write(failure,{'status':'FAIL','type':type(e).__name__,'reason':str(e),
            'freeze_sha256':a.freeze_sha256,'progress':state})
        raise


if __name__=='__main__':main()
