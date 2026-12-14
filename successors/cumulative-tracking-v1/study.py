"""Exclusive no-reset discrepancy capture and byte-exact source replay."""
import argparse
import records as common
import engine
import kernel


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256'); args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256); path = common.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and common.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result, _ = engine.execute(args.freeze_sha256, protocol, kernel)
    common.checked(args.freeze_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact study replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'sha256': common.sha(path), 'slots': len(result['rows']), 'pairs': result['pair_intervals_checked']})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
