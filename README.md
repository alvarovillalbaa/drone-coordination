# drone-coordination

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

Last updated: 2026-11-21

The [incoming-travel successor](successors/incoming-travel-v1/README.md)
now closes the two exposed 7..8 count gaps, so all 48 fixed serial-family count
roles have exact maxima. Its [findings](docs/results/2026/11-21/incoming-travel-findings.md)
prove a necessary 43 s of processing against the unchanged 35 s cutoff in both
open map-1006-n8 roles; their accepted seven-task witnesses remain unchanged.
Both complete runtime replays and separate audits pass. This is a stronger
upper certificate on reused source scenarios, without a new plan, physical
qualification or arbitrary-motion optimum.

The [task-cardinality successor](successors/task-cardinality-v1/README.md)
now closes46of48offline maximum-count questions in the same fixed-route serial
family. Its [findings](docs/results/2026/11-20/task-cardinality-findings.md)
retain all24scenarios and both grids,with38complete witnesses. One eight-task
scenario completes all tasks in both grids where the old best rules attained
seven;two other grid roles retain7..8count gaps after the frozen route cap.
The new reference knows the full task/release list,so this is not a fair online
or native-policy improvement claim. Physical tracking and operating qualification
remain open;all older partial/negative outcomes stay unchanged.

The [task-service successor](successors/task-service-v1/README.md) now constructs
actual source task visits with dwell, deadlines and whole-fleet prefix energy.
Its [findings](docs/results/2026/11-19/task-service-findings.md) retain all 192
plans and 960 task slots: 134 plans complete and 58 remain partial, with 785
task services and 175 incomplete records. Three source scenarios fail even a
service-only hover bound within this all-active serial class. The finer grid
reduces task_id completion in one scenario by changing its greedy choices.
These new ideal reference rules are separate from native-policy comparisons;
partial energy covers only the checked prefix. Physical tracking and fault or
landing dynamics remain unresolved.

The [serial endpoint planner](successors/serial-roadmap-v1/README.md) now constructs
new C1references on8/4m lattices while preserving source start/final positions.
Its [findings](docs/results/2026/11-19/serial-roadmap-findings.md) retain all192
requests:each grid has39plans and57necessary endpoint refusals. Ten formerly
violating interiors get new spatial references. Twenty-four plans per grid
are zero-motion contracts;15move,and all arrive by56.75s. Independent geometry
and timing witnesses pass. Only endpoints are preserved;task service,energy,
fault chronology and native mission scores do not transfer.

The [continuous static-geometry study](successors/cubic-geometry-v1/README.md)
now checks all599,040queries on the96native/cubic case pairs. Its
[findings](docs/results/2026/11-19/cubic-geometry-findings.md) retain a null
classification change:29cases satisfy all four static geometric conditions
and67retain modeled violations in either curve family. All witnesses and
transition cells remain;independent algebra and four exact phase replays pass.
Common slowing preserves these static classifications. This conditional point
reference check does not qualify a physical body,tracking or mission schedule.

The [continuous-velocity reference study](successors/cubic-reference-v1/README.md)
now preserves every recorded position knot across96source slots while changing
their interior curves. Its [findings](docs/results/2026/11-19/cubic-reference-findings.md)
retain480histories and38,400cubic segments:267histories exceed the declared
numerical ground-space limits,213respect them,and60fleets need uniform slowing
of this fixed reference. A separate exact audit and four byte-exact replays pass.
This offline reference uses future intervals and changes interior geometry and timing;
native mission scores,physical tracking and separation guarantees do not transfer.

The [cumulative-error successor](successors/cumulative-tracking-v1/README.md)
compares the earlier per-tick uncertainty reset against one initial error epoch
on the same 96 source slots. Its [findings](docs/results/2026/11-19/cumulative-tracking-findings.md)
retain 1,781,760 classifications: under the small card, 90,693 previously clear
1 m pair intervals lose conditional clearance. All 96 original local certificate
hashes match, and 599 whole-time additive error histories pass separate checks.
These are model-overlap opportunities, not new observed accidents. Sensing
updates, physical error coverage, actual vehicle constraints and flight validity
remain open. The [verification receipt](docs/results/2026/11-19/cumulative-tracking-verification.json)
records current native and successor replay with preserved prior outcomes.

The additive [tracking-ball study](successors/tracking-tube-v1/README.md) now
evaluates continuous pair clearance under four authored position/velocity/
acceleration error budgets on the same 96 acceleration slots. Its
[findings](docs/results/2026/11-18/tracking-tube-findings.md) retain all nominal
outcomes: 146 and 879 previously clear pair intervals lose the 1 m guarantee
under the small and large cards. Ball overlap is loss of a conditional guarantee,
not a newly observed collision. No error-bound calibration, closed-loop policy
change, physical validation or operating authority follows.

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
limits and fallback semantics. The [spec](docs/provenance/AE-04-drone-coordination.md),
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

The additive [continuous-motion measurement](docs/continuous-motion-v1.md)
recomputes all 96 original acceleration slots under those same latency tapes and
audits within-step quadratic separation. It preserves the original chord
approximation and outcomes; its numerical bounds are conditional on the model,
not aircraft measurement or safety evidence.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
