"""Original trajectory replay supplies endpoints; prior geometry is a control."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import routed_records as record

PARENT=record.HERE.parent/'cubic-geometry-v1'
sys.path.insert(0,str(PARENT))
import ledger as parent_ledger
import input_tree as parent_inputs
assert Path(parent_ledger.__file__).resolve()==PARENT/'ledger.py'
assert Path(parent_inputs.__file__).resolve()==PARENT/'input_tree.py'
sys.path.insert(0,str(record.HERE))


def inputs():
    binding=record.load(record.HERE/'source-binding.json')
    parent_ledger.checked(binding['parent_freeze_sha256'])
    study=record.load(PARENT/'results/study.json');audit=record.load(PARENT/'results/audit.json')
    if (record.sha(PARENT/'results/study.json'),record.sha(PARENT/'results/audit.json'))!=(binding['parent_study_sha256'],binding['parent_audit_sha256']):raise ValueError('parent pins')
    if study['status']!=audit['status'] or audit['status']!='PASS' or audit['study_sha256']!=binding['parent_study_sha256']:raise ValueError('unaccepted parent')
    rows={(r['scenario_id'],r['arm']):r for r in study['rows']}
    if len(rows)!=96:raise ValueError('parent cohort')
    return (*parent_inputs.inputs()[:5],rows)


def case(s,arm,outcomes,timings,configs,nominal,old):
    source=parent_inputs.parent_source.parent
    frames,context=source.replay(s,arm,outcomes,timings,configs,nominal)
    if context['trace_sha256']!=old['trace_sha256']:raise ValueError('parent trace mismatch')
    starts=[tuple(map(Q,v['position_m'])) for v in s['vehicles']]
    goals=[tuple(map(Q,v)) for v in frames[-1]['positions_m']]
    fence,boxes=parent_inputs.geometry(s)
    return {'starts':starts,'goals':goals,'fence':fence,'rectangles':boxes,'separation':Q(s['separation_m']),
        'collision':Q(s['collision_m']),'speed_cap':Q(s['speed_m_s']),'acceleration_cap':Q(s['accel_m_s2']),
        'grid_anchor':Q(s['cell_m'])/2,'world_size':Q(s['size_m']),'source_horizon':Q(s['horizon_s'])},context


def prior_status(row):
    counts=row['counts']['cubic_reference']
    return 'VIOLATION' if any(v['VIOLATION'] for v in counts.values()) else 'UNRESOLVED' if any(v['UNRESOLVED'] for v in counts.values()) else 'CLEAR'
