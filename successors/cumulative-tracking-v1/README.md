# Cumulative tracking discrepancy

Read the [protocol](protocol.json), [derivation](reference.md),
[source bindings](source-binding.json) and
[findings](../../docs/results/2026/11-19/cumulative-tracking-findings.md).
All 96 original acceleration slots and their measured latency inputs remain
unchanged. The factor is per-tick uncertainty reset versus one original epoch.

From this directory, using the actual SHA256 pins in the
[verification receipt](../../docs/results/2026/11-19/cumulative-tracking-verification.json):

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

The full-time error examples are mathematical additive histories. Actual vehicle
constraints, physical error coverage, sensing updates and flight operation remain
unverified. Earlier studies, negatives and source-export failures stay intact.
