"""Read-only original latency replay and admitted parent curve reconstruction."""
import hashlib
from fractions import Fraction as Q
from pathlib import Path
import sys
import ledger

PARENT=ledger.HERE.parent/'cubic-reference-v1'
sys.path.insert(0,str(PARENT))
import record as parent_record
import source as parent_source
assert Path(parent_record.__file__).resolve()==PARENT/'record.py'
assert Path(parent_source.__file__).resolve()==PARENT/'source.py'
sys.path.insert(0,str(ledger.HERE))


def inputs():
    binding=ledger.load(ledger.HERE/'source-binding.json')
    parent_record.checked(binding['parent_freeze_sha256'])
    study=ledger.load(PARENT/'results/study.json');audit=ledger.load(PARENT/'results/audit.json')
    if ledger.sha(PARENT/'results/study.json')!=binding['parent_study_sha256'] or ledger.sha(PARENT/'results/audit.json')!=binding['parent_audit_sha256']:raise ValueError('parent pins')
    if study['status']!=audit['status'] or audit['status']!='PASS' or audit['study_sha256']!=binding['parent_study_sha256']:raise ValueError('unaccepted parent')
    index={(r['scenario_id'],r['arm']):r for r in study['rows']}
    if len(index)!=96:raise ValueError('parent cohort')
    return (*parent_source.parent.checked(),index)


def build(scenario,frames,old,independent=False):
    histories=parent_source.histories(scenario,frames);h=Q(scenario['dt_s']);all_curves=[[],[]]
    if independent:
        method=ledger.module('_spatial_parent_constraint_solve',PARENT/'audit.py')
    else:method=ledger.module('_spatial_parent_hermite_formula',PARENT/'kernel.py')
    for history,receipt in zip(histories,old['vehicles'],strict=True):
        if history['vehicle_index']!=receipt['vehicle_index']:raise ValueError('parent vehicle identity')
        native=[list(c)+[(Q(0),Q(0))] for c in history['source_curves']];cubic=[];digest=hashlib.sha256()
        for p0,p1,v0,v1 in zip(history['positions'],history['positions'][1:],history['tangents'],history['tangents'][1:]):
            if independent:
                axes=[method.solve_axis(p0[a],p1[a],v0[a],v1[a],h) for a in range(2)]
                c=[tuple(axis[k] for axis in axes) for k in range(4)]
            else:c=method.curve(p0,p1,v0,v1,h)
            digest.update(ledger.encoded([[str(x) for x in row] for row in c]));cubic.append(c)
        if digest.hexdigest()!=receipt['cubic_coefficients_sha256']:raise ValueError('parent curve coefficients differ')
        all_curves[0].append(native);all_curves[1].append(cubic)
    return all_curves


def geometry(s):
    pad=.6
    fence=(Q(pad),Q(s['size_m']-pad))
    boxes=[tuple(Q(x) for x in (b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad)) for b in s['obstacles_m']]
    return fence,boxes
