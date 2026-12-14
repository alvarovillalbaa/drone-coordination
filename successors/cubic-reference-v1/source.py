"""Shared source replay and explicit offline knot/tangent selection."""
import math
from fractions import Fraction as Q
import record
import sys

parent=record.module('_cubic_original_source',record.HERE.parent/'tracking-tube-v1/source.py')
sys.path.insert(0,str(record.HERE))
cm=parent.cm


def histories(scenario,frames):
    n=len(scenario['vehicles']);dt=Q(scenario['dt_s']);count=round(scenario['horizon_s']/scenario['dt_s'])
    if scenario['dynamics']!='acceleration' or len(frames)!=count or n not in (2,8):raise ValueError('registered source domain')
    positions=[[tuple(map(Q,v['position_m']))] for v in scenario['vehicles']]
    raw=[[] for _ in range(n)];modes=[[] for _ in range(n)];velocities=[[0.,0.] for _ in range(n)]
    old=[v['position_m'] for v in scenario['vehicles']]
    for tick,f in enumerate(frames):
        if Q(f['time_s'])!=(tick+1)*dt:raise ValueError('source chronology')
        now=tick*scenario['dt_s'];wind=(scenario['wind_m_s']*math.sin(now/9),scenario['wind_m_s']*math.cos(now/11))
        for i in range(n):
            curve=cm.motion_curve(old[i],velocities[i],f['positions_m'][i],f['velocities_m_s'][i],scenario['dt_s'],wind,f['modes'][i],scenario['accel_m_s2'])
            raw[i].append(curve);modes[i].append(f['modes'][i]);positions[i].append(tuple(map(Q,f['positions_m'][i])))
        old,velocities=f['positions_m'],f['velocities_m_s']
    out=[]
    for i in range(n):
        tangents=[(Q(0),Q(0))];jumps=0;max_jump=max_closure=Q(0)
        for j in range(1,count):
            left=tuple((raw[i][j-1][1][a]+2*raw[i][j-1][2][a])/dt for a in range(2))
            right=tuple(raw[i][j][1][a]/dt for a in range(2))
            jump=sum((a-b)**2 for a,b in zip(left,right));jumps+=int(jump>0);max_jump=max(max_jump,jump)
            tangent=tuple((a+b)/2 for a,b in zip(left,right)) if modes[i][j-1]==modes[i][j]=='active' else (Q(0),Q(0))
            tangents.append(tangent)
        tangents.append((Q(0),Q(0)))
        for j,c in enumerate(raw[i]):
            max_closure=max(max_closure,sum((sum(c[k][a] for k in range(3))-positions[i][j+1][a])**2 for a in range(2)))
        out.append({'vehicle_index':i,'positions':positions[i],'tangents':tangents,'source_curves':raw[i],'modes':modes[i],
            'native_velocity_jumps_nonzero':jumps,'native_max_velocity_jump_squared':str(max_jump),
            'native_max_endpoint_closure_squared':str(max_closure)})
    return out
