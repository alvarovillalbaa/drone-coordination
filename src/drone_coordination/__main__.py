import argparse
import json
import sys
from .allocation import METHODS
from .scenarios import scenario
from .simulation import run


def main():
    p = argparse.ArgumentParser(description="AE-04 offline simulation; never controls equipment")
    p.add_argument("--scenario", help="v1 scenario JSON; omit for built-in fixture")
    p.add_argument("--method", choices=METHODS, default="greedy")
    p.add_argument("--weights", help="learned-card JSON; mandatory for learned allocator")
    p.add_argument("--fleet", type=int, choices=(2, 4, 8, 16, 64, 256), default=4)
    p.add_argument("--trace", action="store_true")
    args = p.parse_args()
    try:
        s = json.load(open(args.scenario)) if args.scenario else scenario(fleet=args.fleet)
        if args.method == "learned" and not args.weights:
            raise ValueError("learned method requires frozen weights")
        weights = json.load(open(args.weights))["weights"] if args.weights else None
        result, timing = run(s, args.method, weights, trace=args.trace)
        if not args.trace:
            result.pop("events"); result.pop("frames")
        print(json.dumps({"result": result, "timing": timing}, allow_nan=False, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
