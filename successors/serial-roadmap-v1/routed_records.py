"""Strict bounded records for retrospective endpoint-preserving references."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from fractions import Fraction as Q

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];ROOT=OWNER.parent
VERSION='ae04/serial-roadmap/1.0.0'


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs,
        parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def packed_world(world):
    def convert(value):
        if isinstance(value,Q):return str(value)
        if isinstance(value,(list,tuple)):return [convert(v) for v in value]
        if isinstance(value,dict):return {k:convert(v) for k,v in value.items()}
        raise ValueError('world contains an unsupported value')
    return convert(world)


def unpacked_world(world):
    vectors={'starts','goals','rectangles'}
    return {k:[tuple(map(Q,p)) for p in v] if k in vectors else tuple(map(Q,v)) if k=='fence' else Q(v) for k,v in world.items()}


def write(path,value):
    raw=encoded(value)
    if len(raw)>4194304:raise ValueError('report cap')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)


def checked(expected):
    if sha(HERE/'freeze.json')!=expected:raise ValueError('external freeze mismatch')
    for base,files in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for name,h in files.items():
            path=base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base):raise ValueError('unconfined source')
            if sha(path)!=h:raise ValueError('source changed:'+name)
    return load(HERE/'protocol.json')
