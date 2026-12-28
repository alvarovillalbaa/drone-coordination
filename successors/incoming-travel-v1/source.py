"""Reopen pinned parent bytes and separate route-audit APIs without copies."""
from pathlib import Path
import sys
import types
import record

PARENT = record.OWNER/'successors/task-cardinality-v1'
PINS = {
    'record.py': 'dcc27c6643084094d138ecc8f580e583db827bfad104b2c42832fc8371e2d4bb',
    'inherit.py': '9ad6a84adbb2f8c2e3959abf2e6f53f6df274eedaf3aa972e2d210ea4137ba60',
    'audit.py': '88807bc993ed736fb5a14e30c889360277194351bd849e70566303d5814bcd89',
    'protocol.json': 'ac620f1d4aa41e0237d38544e6cda454f8055038ef3b3d5d45733ce478f94e32',
    'freeze.json': 'aaac22711e58128444c0ff471877d97b82970e008bf4ceb8bd6528863348b1e5',
    'results/study.json': '443c74d3ff87ae0cda49222cb4562c494c54b2da65d66d3b38aa7dd3983e8938',
    'results/audit.json': '0db48247fd6a2f308e8312702b763c0b57be093dde15ea1479dcccc53068292d',
    'results/proof.json.gz': 'a39e6c9be23767d87c771d7119542566b7c5479662001755df63230e19a54a51',
}


def module(filename, bindings=None):
    path = PARENT/filename
    if record.sha(path) != PINS[filename]:
        raise ValueError('parent code identity:'+filename)
    name = '_incoming_parent_'+path.stem
    if name in sys.modules:
        value = sys.modules[name]
        if Path(value.__file__).resolve() != path:
            raise ValueError('parent module origin')
        return value
    value = types.ModuleType(name)
    value.__file__ = str(path)
    saved = {key: sys.modules.get(key) for key in bindings or {}}
    try:
        sys.modules.update(bindings or {})
        exec(compile(path.read_bytes(), str(path), 'exec'), value.__dict__)
    finally:
        for key, old in saved.items():
            if old is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = old
    sys.modules[name] = value
    return value


def shared():
    return module('inherit.py').shared()


def accepted():
    for name, digest in PINS.items():
        if record.sha(PARENT/name) != digest:
            raise ValueError('parent binding:'+name)
    old_record = module('record.py')
    old_record.checked(PINS['freeze.json'])
    report = record.load(PARENT/'results/study.json')
    audit = record.load(PARENT/'results/audit.json')
    if report['status'] != 'PASS' or audit['status'] != 'PASS' or audit['study_sha256'] != PINS['results/study.json']:
        raise ValueError('parent accepted result binding')
    return report


def audit_api():
    return module('audit.py', {'inherit': module('inherit.py'), 'record': module('record.py')})
