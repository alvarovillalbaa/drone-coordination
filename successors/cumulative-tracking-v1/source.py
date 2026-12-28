"""Read-only original latency replay and exact nominal curve reconstruction."""
import importlib.util
import math
from fractions import Fraction as Q
from pathlib import Path
import records as common

path = Path(__file__).resolve().parents[1]/'tracking-tube-v1/source.py'
spec = importlib.util.spec_from_file_location('_cumulative_nominal_source', path)
parent = importlib.util.module_from_spec(spec); spec.loader.exec_module(parent)
cm = parent.cm


def inputs():
    cases, outcomes, timings, configs, nominal = parent.checked()
    old = common.load(common.OWNER/'successors/tracking-tube-v1/results/study.json')
    index = {(r['scenario_id'], r['arm']): r for r in old['rows']}
    if old['status'] != 'PASS' or len(index) != 96:
        raise ValueError('complete exposed local-ball cohort')
    cards = common.load(common.OWNER/'successors/tracking-tube-v1/cards.json')['cards']
    return cases, outcomes, timings, configs, nominal, index, cards


def curves(scenario, frames):
    cm_scenario = parent.parent.validate_scenario(scenario)
    n = len(cm_scenario['vehicles']); dt = cm.number(scenario['dt_s'])
    if scenario['dynamics'] != 'acceleration' or n not in (2, 8) or len(frames) != round(scenario['horizon_s']/scenario['dt_s']):
        raise ValueError('complete registered acceleration trace')
    old = [v['position_m'] for v in scenario['vehicles']]; velocity = [[0., 0.] for _ in old]; modes = ['active']*n
    for tick, frame in enumerate(frames):
        if abs(cm.number(frame['time_s'])-(tick+1)*dt) > Q(1, 10**9):
            raise ValueError('source chronology')
        if any(len(frame[key]) != n for key in ('positions_m', 'velocities_m_s', 'modes')):
            raise ValueError('complete source frame')
        now = tick*scenario['dt_s']; wind = [scenario['wind_m_s']*math.sin(now/9), scenario['wind_m_s']*math.cos(now/11)]
        out = []
        for i in range(n):
            if modes[i] != 'active' and frame['modes'][i] == 'active':
                raise ValueError('unsupported reactivation')
            out.append(cm.motion_curve(old[i], velocity[i], frame['positions_m'][i], frame['velocities_m_s'][i],
                                       scenario['dt_s'], wind, frame['modes'][i], scenario['accel_m_s2']))
        yield tick, dt*tick, dt, out, frame['modes']
        old, velocity, modes = frame['positions_m'], frame['velocities_m_s'], frame['modes']
