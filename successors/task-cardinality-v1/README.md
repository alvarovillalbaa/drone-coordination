# Offline task-cardinality certificates in the fixed serial route family

Version `ae04/task-cardinality/1.0.0`,2026-11-20.

The [protocol](protocol.json) and [derivation](reference.md) ask whether the
same24source scenarios and8/4m grids admit more completed tasks than the four
older ideal priority rules. Each of48count cases retains all source tasks,
all-fleet hover and full deadline/geometry/energy constraints. The objective is
task count only. Complete task/release knowledge makes this an offline reference,
without a fair online/native-policy improvement claim.

The [study](results/study.json),[audit](results/audit.json),
[findings](../../docs/results/2026/11-20/task-cardinality-findings.md) and
[verification](../../docs/results/2026/11-20/task-cardinality-verification.json)
retain attained witnesses,upper proofs and every deterministic resource-cap gap.
The [parent](../task-service-v1/README.md) owns the unchanged motion/energy model
and original192reference results. Pinned APIs are reused in place,without source
copies,new measurements or source acquisitions.

```sh
python3 -B -m unittest discover -s successors/task-cardinality-v1/tests/unit
python3 -B successors/task-cardinality-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/task-cardinality-v1/audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Use exact pins from verification. Count optimality concerns only the declared
fixed-route service-only serial family. Makespan,energy,arbitrary motion,
physical flight,safety,control and operating authority remain outside the result.
No installation,publication or recovered-laptop merge is implied.
