"""Strict, confined and exclusive bounded scientific records (isolated namespace)."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]
VERSION = 'ae04/cumulative-tracking/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate JSON key: '+key)
            out[key] = value
        return out
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('nonfinite JSON: '+value)))


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, value):
    raw = encoded(value)
    if len(raw) > 4194304:
        raise ValueError('4MiB record cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(expected):
    if sha(HERE/'freeze.json') != expected:
        raise ValueError('external freeze mismatch')
    for base, files in ((HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])):
        for name, digest in files.items():
            p = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or p.is_symlink() or not p.resolve().is_relative_to(base):
                raise ValueError('unconfined source')
            if sha(p) != digest:
                raise ValueError('bound source changed: '+name)
    return load(HERE/'protocol.json')
