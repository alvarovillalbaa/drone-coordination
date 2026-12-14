"""Strict source-bound records for the offline reference construction."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];ROOT=OWNER.parent
VERSION='ae04/cubic-reference/1.0.0'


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


def fourth_root(value,bits=64,upper=False):
    from math import isqrt
    value=Q(value)
    if value<0:raise ValueError('negative fourth power')
    scale=1<<bits;n=isqrt(isqrt(value.numerator*scale**4//value.denominator))
    if upper and Q(n,scale)**4<value:n+=1
    result=Q(n,scale)
    assert result**4>=value if upper else result**4<=value
    return result


def dilation(speed_lo,speed_hi,accel_squared,speed_cap,accel_cap):
    if not 0<=speed_lo<=speed_hi or accel_squared<0 or min(speed_cap,accel_cap)<=0:raise ValueError('invalid peak or cap')
    lower=max(Q(1),speed_lo**2/speed_cap**4,accel_squared/accel_cap**2)
    upper=max(Q(1),speed_hi**2/speed_cap**4,accel_squared/accel_cap**2)
    lo,hi=fourth_root(lower),fourth_root(upper,upper=True)
    if speed_hi/hi**2>speed_cap**2 or accel_squared/hi**4>accel_cap**2:raise AssertionError('retiming sufficiency')
    status='WITHIN_LIMITS' if speed_hi<=speed_cap**2 and accel_squared<=accel_cap**2 else 'EXCEEDS_LIMIT' if speed_lo>speed_cap**2 or accel_squared>accel_cap**2 else 'UNRESOLVED'
    return {'uniform_dilation_lower':str(lo),'uniform_dilation_upper':str(hi),'native_rate_status':status}
