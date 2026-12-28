"""Explicit pinned parent geometry,source and numerical APIs; no code copies."""
import hashlib
from pathlib import Path
import sys
import types
OWNER=Path(__file__).resolve().parents[2]; PARENT=OWNER/'successors/task-service-v1'; ROAD=OWNER/'successors/serial-roadmap-v1'
PINS={'service_records.py':'53dcc1cb8628e7fcb40c7fa3c21b4c54b79291e461f8062a21ddcf7057e36934',
 'service_inputs.py':'47165174ad4c84dcbec4684505d6666721a8571575130c4090922a0f33226991',
 'service_planner.py':'038305b3df76437e146c07b10849b153c0fa6be9dfb8c46d98626f95c82900d3',
 'service_audit.py':'d5066ebe5401cd706032d9e575e843f8d9b29b15388100fce981f9edc1effebf',
 'results/study.json':'3941fa1b694c992c7d8c80a9fa238631c988e2bc6bcc080ad58fde22c7653f56',
 'results/audit.json':'457e9b6a6064359ae2f634b28d3dd65e28f27dd515cb4966ccb20026386805be'}
def module(name,filename):
    path=PARENT/filename; raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[filename]: raise ValueError('parent source identity:'+filename)
    if name in sys.modules:
        value=sys.modules[name]
        if Path(value.__file__).resolve()!=path: raise ValueError('parent module origin:'+name)
        return value
    value=types.ModuleType(name); value.__file__=str(path); sys.modules[name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__); return value
def shared():
    module('service_records','service_records.py'); return module('service_inputs','service_inputs.py')
def primary():
    shared(); return module('_cardinality_primary_parent','service_planner.py')
def secondary():
    shared(); return module('_cardinality_secondary_parent','service_audit.py')
def parent():
    records=module('service_records','service_records.py')
    for filename in ['results/study.json','results/audit.json']:
        if records.sha(PARENT/filename)!=PINS[filename]: raise ValueError('parent outcome identity')
    result=records.load(PARENT/'results/study.json'); audit=records.load(PARENT/'results/audit.json')
    if result['status']!=audit['status'] or result['status']!='PASS' or audit['study_sha256']!=PINS['results/study.json']: raise ValueError('parent audit binding')
    return result
