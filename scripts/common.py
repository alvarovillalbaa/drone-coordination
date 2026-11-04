import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = encoded(value)
    if path.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    path.write_bytes(data)


def read(path):
    path = Path(path)
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scientific_files():
    return sorted([*ROOT.glob("src/**/*.py"), *ROOT.glob("tests/unit/*.py"),
                   *ROOT.glob("scripts/*.py"), ROOT / "environment.json"])


def compare(a, b, location="root"):
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        if a != b: raise AssertionError(location)
    elif isinstance(a, int) and isinstance(b, int):
        if a != b: raise AssertionError(location)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > 2e-11 * (1 + max(abs(a), abs(b))):
            raise AssertionError((location, a, b))
    elif isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys(): raise AssertionError(location + " keys")
        for k in a: compare(a[k], b[k], location + "." + k)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): raise AssertionError(location + " length")
        for i, (x, y) in enumerate(zip(a, b)): compare(x, y, location + f"[{i}]")
    else:
        raise AssertionError((location, type(a), type(b)))
