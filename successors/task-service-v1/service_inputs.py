"""Canonical scenarios only; no outcome, latency or trained weight inputs."""
from fractions import Fraction as Q
import gzip
import sys
import service_records as record

sys.path.insert(0,str(record.OWNER/'src'))
from drone_coordination.contracts import validate_scenario

def inputs():
    cases=record.decode(gzip.decompress((record.OWNER/'experiments/main-v1/cases.json.gz').read_bytes()))
    cases=[validate_scenario(s) for s in cases if s['dynamics']=='acceleration']
    assert len(cases)==24 and sum(len(s['tasks']) for s in cases)==120
    assert len({s['id'] for s in cases})==24 and len({s['seed'] for s in cases})==12
    assert all(len(s['vehicles']) in [2,8] and len(s['tasks'])==len(s['vehicles']) for s in cases)
    return cases

def world(s,positions,moving,target):
    goals=list(positions);goals[moving]=tuple(map(Q,target));pad=.6
    return {'starts':list(positions),'goals':goals,'fence':(Q(pad),Q(s['size_m']-pad)),
        'rectangles':[tuple(Q(x) for x in (b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad)) for b in s['obstacles_m']],
        'separation':Q(s['separation_m']),'collision':Q(s['collision_m']),
        'speed_cap':Q(s['speed_m_s']),'acceleration_cap':Q(s['accel_m_s2']),
        'grid_anchor':Q(s['cell_m'])/2,'world_size':Q(s['size_m']),'source_horizon':Q(s['horizon_s'])}

def cutoff(s):
    loss=s['faults']['localization_loss_s']
    return min(Q(s['horizon_s']),Q(loss)) if loss is not None else Q(s['horizon_s'])

def budget(s,v):return Q(s['capacity_wh'])*(Q(v['soc'])-Q(.15))

def energy(s,t,integrals):return [(Q(s['hover_w'])*t+Q(s['move_w_per_m_s2'])*x)/3600 for x in integrals]
