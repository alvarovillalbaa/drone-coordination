"""Exclusive bounded reports and canonical compressed proof payloads."""
from fractions import Fraction as Q
import gzip
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent; OWNER=HERE.parents[1]; VERSION='ae04/task-cardinality/1.0.0'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):
    if isinstance(x,Q): return str(x)
    if isinstance(x,dict): return {k:pack(v) for k,v in x.items()}
    return [pack(v) for v in x] if isinstance(x,(list,tuple)) else x
def encoded(x): return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(x): return hashlib.sha256(encoded(x)).hexdigest()
def decode(raw):
    def unique(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def load(p): return decode(p.read_bytes())
def write(p,x):
    raw=encoded(x)
    if len(raw)>8388608: raise ValueError('8MiB report cap')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as stream: stream.write(raw)
def checked(pin):
    if sha(HERE/'freeze.json')!=pin: raise ValueError('external freeze identity')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            path=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or path.is_symlink() or not path.resolve().is_relative_to(base) or sha(path)!=h: raise ValueError('bound source/path:'+n)
    return load(HERE/'protocol.json')
def proof(value,mode):
    raw=encoded(value); path=HERE/'results/proof.json.gz'
    if len(raw)>33554432: raise ValueError('32MiB canonical proof cap')
    if mode=='capture':
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream: stream.write(gzip.compress(raw,mtime=0))
    else:
        with gzip.open(path,'rb') as stream: old=stream.read(33554433)
        if old!=raw: raise ValueError('exact logical proof replay differs')
    return {'path':'results/proof.json.gz','canonical_bytes':len(raw),'canonical_sha256':hashlib.sha256(raw).hexdigest(),
        'gzip_bytes':path.stat().st_size,'gzip_sha256':sha(path)}
def read_proof(binding):
    if binding['path']!='results/proof.json.gz': raise ValueError('proof path')
    path=HERE/binding['path']
    if path.is_symlink() or sha(path)!=binding['gzip_sha256'] or path.stat().st_size!=binding['gzip_bytes']: raise ValueError('proof container')
    with gzip.open(path,'rb') as stream: raw=stream.read(33554433)
    if len(raw)>33554432 or len(raw)!=binding['canonical_bytes'] or hashlib.sha256(raw).hexdigest()!=binding['canonical_sha256']: raise ValueError('canonical proof')
    value=decode(raw)
    if encoded(value)!=raw: raise ValueError('canonical encoding')
    return value
