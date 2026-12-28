# Continuous separation with bounded tracking discrepancy

This additive AE-04 study asks how whole-interval nominal clearance changes
when position, velocity and acceleration discrepancies have explicit bounds.
It replays the same 96 acceleration slots with the original planning-latency
tapes. It changes no assignment, controller, trajectory or prior result.

The four [cards](cards.json) are authored sensitivity assumptions. A ball
overlap means clearance is not established for that relaxed error family;
it is not a newly observed collision or a feasible aircraft maneuver. Read the
[derivation and limits](reference.md), [protocol](protocol.json) and
[source audit](source-audit.json). Physical uncertainty coverage is unverified.

Python 3.11+ standard library only. `experiment.py seal` exclusively records
the scientific freeze before capture. Capture, audit and exact replays require
external freeze/result hashes. No original frozen files are edited. Authored
T2 controls are in `tests/unit`.

