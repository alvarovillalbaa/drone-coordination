"""Complete exact reference/scaling tables with outward decimal presentation."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from math import isqrt
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/cubic-reference-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='7b917d576d910c6b9ce80ca219471736fde5687d970da57438748904b4b31bc1'


def decimal(value,upper=False):
    v=Q(value)*10**12;n=-((-v.numerator)//v.denominator) if upper else v.numerator//v.denominator
    x=abs(n);return ('-' if n<0 else '')+str(x//10**12)+'.'+str(x%10**12).zfill(12)


def sqrt_bound(value,upper=False):
    v=Q(value);scale=1<<80;n=isqrt(v.numerator*scale**2//v.denominator)
    if upper and Q(n,scale)**2<v:n+=1
    return Q(n,scale)


def analyze():
    record.checked(FREEZE);study=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert study['status']==audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json')
    tables={'cubic-reference-fleets.csv':[],'cubic-reference-vehicles.csv':[],'cubic-reference-cover.csv':[]};statuses=Counter();lambda_width=Q(0)
    for row in study['rows']:
        base={k:row[k] for k in ('scenario_id','arm','map_seed','fleet')}
        fleet=dict(base,**{k:row[k] for k in ['fleet_dilation_lower','fleet_dilation_upper','retimed_horizon_lower_s','retimed_horizon_upper_s']})
        for key in ['fleet_dilation','retimed_horizon']:
            lo=Q(row[key+'_lower'+('_s' if key=='retimed_horizon' else '')]);hi=Q(row[key+'_upper'+('_s' if key=='retimed_horizon' else '')])
            fleet[key+'_lo_outward']=decimal(lo);fleet[key+'_hi_outward']=decimal(hi,True)
        tables['cubic-reference-fleets.csv'].append(fleet)
        for v in row['vehicles']:
            data=dict(base,**{k:v[k] for k in ['vehicle_index','segments','native_rate_status','speed_squared_lower','speed_squared_upper',
                'acceleration_squared_peak','uniform_dilation_lower','uniform_dilation_upper','native_velocity_jumps_nonzero',
                'native_max_velocity_jump_squared','native_max_endpoint_closure_squared','leaf_cells','refinements','cubic_coefficients_sha256']})
            data.update({'peak_speed_lo_outward_m_s':decimal(sqrt_bound(v['speed_squared_lower'])),
                'peak_speed_hi_outward_m_s':decimal(sqrt_bound(v['speed_squared_upper'],True),True),
                'peak_acceleration_lo_outward_m_s2':decimal(sqrt_bound(v['acceleration_squared_peak'])),
                'peak_acceleration_hi_outward_m_s2':decimal(sqrt_bound(v['acceleration_squared_peak'],True),True),
                'dilation_lo_outward':decimal(v['uniform_dilation_lower']),'dilation_hi_outward':decimal(v['uniform_dilation_upper'],True)})
            tables['cubic-reference-vehicles.csv'].append(data);statuses[v['native_rate_status']]+=1
            lambda_width=max(lambda_width,(Q(v['uniform_dilation_upper'])-Q(v['uniform_dilation_lower']))/Q(v['uniform_dilation_upper']))
            for segment,cells in enumerate(v['cover']):
                for depth,index in cells:tables['cubic-reference-cover.csv'].append(dict(base,vehicle_index=v['vehicle_index'],segment=segment,
                    dyadic_depth=depth,dyadic_index=index,u_lower=str(Q(index,1<<depth)),u_upper=str(Q(index+1,1<<depth))))
    fleets=study['rows'];vehicles=[v for r in fleets for v in r['vehicles']]
    summary={'slots':len(fleets),'vehicle_histories':len(vehicles),'cubic_segments':sum(v['segments'] for v in vehicles),
        'native_rate_statuses':dict(statuses),'fleet_slowing_required':sum(Q(r['fleet_dilation_lower'])>1 for r in fleets),
        'fleet_rate_certified':sum(Q(r['fleet_dilation_upper'])==1 for r in fleets),
        'fleet_dilation_min_lower':str(min(Q(r['fleet_dilation_lower']) for r in fleets)),
        'fleet_dilation_max_upper':str(max(Q(r['fleet_dilation_upper']) for r in fleets)),
        'retimed_horizon_min_lower_s':str(min(Q(r['retimed_horizon_lower_s']) for r in fleets)),
        'retimed_horizon_max_upper_s':str(max(Q(r['retimed_horizon_upper_s']) for r in fleets)),
        'maximum_vehicle_relative_dilation_width':str(lambda_width),
        'native_nonzero_velocity_joins':sum(v['native_velocity_jumps_nonzero'] for v in vehicles),
        'native_max_velocity_jump_squared':str(max(Q(v['native_max_velocity_jump_squared']) for v in vehicles)),
        'native_max_endpoint_closure_squared':str(max(Q(v['native_max_endpoint_closure_squared']) for v in vehicles))}
    payloads={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows);payloads[name]=stream.getvalue().encode()
    analysis={'status':'PASS','version':record.VERSION,'pins':{n:record.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json']},
        'summary':summary,'audit_counts':audit['counts'],
        'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'data_rows':len(tables[n])} for n,raw in payloads.items()},
        'physical_validation':False,'native_mission_rerun_on_reference':False,'operating_authority':'none'}
    return analysis,tables,payloads


def main(check):
    analysis,_,payloads=analyze();payloads['cubic-reference-analysis.json']=record.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','summary':analysis['summary'],'audit_counts':analysis['audit_counts'],'CSV':analysis['CSV']})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
