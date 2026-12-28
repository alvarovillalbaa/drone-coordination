# Serial endpoint-preserving reference construction

The new finite planner retains all96retrospective endpoint requests on both
8m and4m lattices. Each grid yields39valid point references and57endpoint
refusals;there is no source failure of the conservative serial roadmap family.
All10requests with compatible endpoints but a violating old interior now have
a constructive spatial replacement. This preserves only endpoint positions,
not source task visits,service,energy or mission success.

| Grid spacing,m | Source slots | Endpoint infeasible | No serial roadmap | Planned | Within80s | Old bad interiors replaced | Moving legs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 96 | 57 | 0 | 39 | 39 | 10 | 41 |
| 4 | 96 | 57 | 0 | 39 | 39 | 10 | 41 |

Twenty-four of the39plans per grid have zero motion because every required
start equals its goal. Fifteen plans per grid move at least one vehicle.
Arrival ranges from0to56.75s;each reference then holds its final positions
until80s. Quiet endpoint contracts are not evidence of task service. The old
missed/completed tasks and learned-policy negatives remain unchanged.

The [protocol](../../../../successors/serial-roadmap-v1/protocol.json) was
frozen after an explicitly exposed [endpoint intake](../../../../successors/serial-roadmap-v1/intake.json).
It had39compatible and57incompatible source endpoint sets before the new
matrix. Nonexclusive final-condition reasons occur in50geofence,10obstacle
and12separation cases. The new capture independently derives those endpoints
from full original-latency trajectory replay. None is projected to a convenient
task site or removed from the192planning rows.

An invalid required endpoint rules out any reference that preserves it under
these point-model constraints. The114resolution-specific refusals retain
256exact endpoint witnesses. This is different from NO_SERIAL_ROADMAP,which
would prove failure only in the finite conservative family. No such source
refusal occurs here;closed cuts,blocked goals,swaps and square-versus-circle
conservatism are exercised in authored controls. They do not establish general
continuous-space or physical completeness.

The planner uses lattice neighbors,visibility links to both endpoints,and a
search over masks of vehicles already at their goals. Only one vehicle moves
at a time. Every other vehicle is held at its start or final point and gets a
closed square reservation with halfwidth equal to the numerical separation.
These squares conservatively contain the forbidden Euclidean disks. Static
obstacles and the inclusive fence use the unchanged native-rounded0.6padding.
This is an offline point reference,not calibrated physical body/error coverage.

For map-1008-n8-p0-acceleration,the auction and learned source endpoint
contracts each route vehicle6through the additional waypoint(4,28). Both grids
choose that point. The longest resulting fleet reference is the learned-origin
contract at56.75s. Source method names identify the old endpoint origin;they
are not new learned-policy evaluations or evidence of an AI advantage.
Two detouring vehicle moves per grid use the roadmap;other moves are direct
or zero-length endpoint transfers. No resolution benefit in plan count or
arrival range is observed on this exposed cohort.

Every nonzero leg follows a monotone rest-to-rest cubic over its straight
segment. Peak speed² is9D²/(4T²) and peak acceleration² is36D²/T⁴. The smallest
quarter-second duration satisfying both numerical caps is retained. For a
1m source-free leg at V=A=1,2.5s is the first allowed duration;using the1.5s
speed-only duration would violate acceleration. All joins have zero speed;
acceleration may jump and finite jerk is not established. The
[derivation and examples](../../../../successors/serial-roadmap-v1/reference.md)
explain closed graph cuts,subset closure and the limits of serialization.

The [primary report](../../../../successors/serial-roadmap-v1/results/study.json)
contains all endpoints,orders,paths,leg schedules and refusals. The
[separate audit](../../../../successors/serial-roadmap-v1/results/audit.json)
checks78reference witnesses across the two grids,328path edges,1,696Euclidean
segment-to-stationary-point projections,82analytic C1legs and82minimal-tick
certificates. It also checks114endpoint refusals with256witnesses and96nested
grid implications. Rectangle intersections use exact orientation geometry,
not the planner's parameter clipping. The planner is absent from the audit
process. Source replay,the written family and records are shared explicitly;
there is no formal proof assistant.

The [192plan rows](serial-roadmap-plans.csv),[82leg rows](serial-roadmap-legs.csv)
and [256endpoint-witness rows](serial-roadmap-endpoint-refusals.csv) expose
the complete matrix. The [family-refusal table](serial-roadmap-family-refusals.csv)
retains its header and zero rows,matching the source outcome. All530CSV rows
and6,286cells are read back. The [verification receipt](serial-roadmap-verification.json)
records30controls per runtime,four exact study/audit replays,12altered-report
integrity refusals and five FND-01derived artifacts with15metadata/integrity
refusals. FND validates metadata and bytes,not physical truth or arbitrary
new planning inputs.

The original16unit/two clock-regression tests per runtime,two native verifiers
and48pilot/480main-slot recorded-latency replay pass. Source export/fresh
installation remain storage-gated. The
[portfolio receipt](../../../../../docs/results/2026/11-19/serial-roadmap-verification.json)
records253older owner files and the other23repository states preserved.
No old source,outcome,curve,task failure or frozen implementation was changed.

All39plans per grid meet the numerical reference caps and arrive within the
80s horizon,but intermediate source visits were discarded. Native task
deadlines/dwell,allocation meaning,energy,wind,communication,fault/landing
chronology and actual tracking have not been replayed on these references.
The57bad final endpoints require a separately declared goal/intent change;
they cannot be repaired while preserving this contract. The next step is an
explicit task-waypoint/service contract with timing and resource checks,then
closed-loop and physical evidence. No new maps,measurements,hardware,
operating authority,publication or recovered-laptop integration is established.

