"""Exclusive full-cohort cubic-reference capture and exact replay."""
import argparse
import hashlib
import time
from fractions import Fraction as Q
import record
import source
import kernel


def measure(history,dt,scenario,settings):
    curves=[kernel.curve(*args,dt) for args in zip(history['positions'],history['positions'][1:],history['tangents'],history['tangents'][1:])]
    polynomials=[kernel.squared(kernel.velocity(c,dt)) for c in curves]
    peak=kernel.peak(polynomials,settings)
    candidates=[(v,j,e) for j,c in enumerate(curves) for e,v in enumerate(kernel.acceleration(c,dt))]
    accel,j,endpoint=max(candidates)
    digest=hashlib.sha256()
    for c in curves:digest.update(record.encoded([[str(x) for x in v] for v in c]))
    result={'vehicle_index':history['vehicle_index'],'segments':len(curves),**peak,'acceleration_squared_peak':str(accel),
        'acceleration_witness':{'segment':j,'endpoint':endpoint,'value_squared':str(accel)},'cubic_coefficients_sha256':digest.hexdigest(),
        **{k:history[k] for k in ['native_velocity_jumps_nonzero','native_max_velocity_jump_squared','native_max_endpoint_closure_squared']}}
    result.update(record.dilation(Q(peak['speed_squared_lower']),Q(peak['speed_squared_upper']),accel,Q(scenario['speed_m_s']),Q(scenario['accel_m_s2'])))
    return result


def capture(freeze,settings):
    cases,outcomes,timings,configs,nominal=source.parent.checked();rows=[];began=time.monotonic()
    for s in cases:
        for arm in source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('capture phase cap')
            frames,context=source.parent.replay(s,arm,outcomes,timings,configs,nominal)
            histories=source.histories(s,frames);vehicles=[measure(h,Q(s['dt_s']),s,settings) for h in histories]
            lo=max(Q(v['uniform_dilation_lower']) for v in vehicles);hi=max(Q(v['uniform_dilation_upper']) for v in vehicles)
            rows.append({'scenario_id':s['id'],'arm':arm,'map_seed':s['seed'],'fleet':len(vehicles),'status':'COMPLETED',**context,
                'source_horizon_s':str(Q(s['horizon_s'])),'source_dt_s':str(Q(s['dt_s'])),
                'numerical_speed_cap_m_s':str(Q(s['speed_m_s'])),'numerical_acceleration_cap_m_s2':str(Q(s['accel_m_s2'])),
                'fleet_dilation_lower':str(lo),'fleet_dilation_upper':str(hi),
                'retimed_horizon_lower_s':str(Q(s['horizon_s'])*lo),'retimed_horizon_upper_s':str(Q(s['horizon_s'])*hi),
                'vehicles':vehicles})
        print({'slots_processed':len(rows),'phase':'primary'},flush=True)
    assert len(rows)==96 and sum(len(r['vehicles']) for r in rows)==480
    assert sum(v['segments'] for r in rows for v in r['vehicles'])==38400
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':freeze,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'rows':rows,'new_measurements':0,'new_independent_maps':0,'source_maps':12,
        'offline_future_dependent_reference':True,'native_mission_rerun_on_reference':False,
        'native_outcomes_or_frames_changed':False,'pair_separation_requalified':False,
        'physical_validation':False,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256');a=p.parse_args();settings=record.checked(a.freeze_sha256);target=record.HERE/'results/study.json'
    try:
        if a.mode=='replay' and record.sha(target)!=a.study_sha256:raise ValueError('external study mismatch')
        report=capture(a.freeze_sha256,settings);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,report)
        elif target.read_bytes()!=record.encoded(report):raise AssertionError('exact study replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        failure=record.HERE/('results/first-failure-study-'+a.mode+'.json')
        if not failure.exists():record.write(failure,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256})
        raise


if __name__=='__main__':main()
