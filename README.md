# drone-coordination

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Last updated: 2026-11-04

AE-04 is an offline workbench for civilian mapping and inspection fleet research.
It compares greedy assignment, a centralized one-round auction, sector-local
decentralized assignment and a small learned linear bidding policy. All proposals
pass delivery-time validation; route planning, reciprocal local avoidance and a
constraint filter are separate layers. Inputs, rejections, failures, energy and
communication accounting remain auditable. Nothing connects to aircraft.

Python 3.11+; runtime dependencies: none. Run without installation:

```sh
PYTHONPATH=src python3.12 -m drone_coordination --fleet 4 --method auction
PYTHONPATH=src python3.12 -m drone_coordination --method learned --weights experiments/training/learned.json
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
PYTHONPATH=src python3.12 -m unittest discover -s tests/regression
PYTHONPATH=src python3.12 scripts/verify.py
PYTHONPATH=src python3.12 scripts/replay.py main-v1
PYTHONPATH=src python3.12 scripts/analyze.py main-v1 --check
PYTHONPATH=src python3.12 scripts/source_export_v3.py --python python3.11
git diff --check
```

`--scenario file.json` accepts a versioned replaceable simulator/task/vehicle
fixture; `--trace` includes per-step replay frames. Invalid inputs exit 2.
The native Python APIs are `scenario()`, `allocate()`, `validate_plan()`, `run()`
and `integrate()`. [Model and contract reference](docs/model.md) defines units,
limits and fallback semantics. The [spec](docs/sources/AE-04-drone-coordination.md),
[acceptance map](docs/acceptance.md), [thesis](reports/thesis.md) and
[release status](docs/release-status.json) define the delivery boundary.

Scaling at 4/16/64/256 vehicles uses kinematics. The separate 2/8 vehicle adapter
adds bounded horizontal acceleration, braking and wind discrepancy; it is not
PX4 SITL, a validated flight model or physical evidence. No external provider,
LLM, purchased compute, physical test or deployment is included. Zero observed
collisions in a subset cannot establish operational safety. Synthetic data and
code have no assigned public redistribution license in this private delivery.
Storage Guard prevented a new dependency environment; source export uses an
already installed second interpreter and does not prove fresh installation.
Human scientific review was deferred by the user's explicit instruction.

Replay v2 recomputes all assignments, states, events and metrics using the
original measured planning-latency tape as an explicit input. It validates the
source, input and latency digests and consumes every recorded clock value. Host
performance cannot be regenerated from a seed. `scripts/study.py replay` and
`source_export.py` retain the superseded fresh-clock attempt for lineage; use
the v2 commands above for deterministic trace replay. A new `study.py run` version
is needed for fresh timing measurements. The [replay protocol](experiments/replay-v2.json)
and [failed attempt](docs/source-export-failed-v1.json) explain this boundary.
