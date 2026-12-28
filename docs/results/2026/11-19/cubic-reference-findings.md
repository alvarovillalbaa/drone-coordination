# Continuous-velocity references through the exposed fleet position knots

All96original acceleration slots,480vehicle histories and38,400steps are
retained. The new offline cubic reference preserves every recorded position
knot and has continuous velocity,stationary endpoints and exactly constant
stopped intervals. Of its480histories,267exceed at least one declared numerical
ground-speed/acceleration limit at the original rate;213respect both. No
comparison remains unresolved. Sixty of96fleets need uniform slowing for this
particular reference;36are certified at the original rate.

| Method | Source slots | Vehicle histories | Histories exceeding a limit | Fleets requiring slowing | Largest sufficient factor,upper outward |
| --- | --- | --- | --- | --- | --- |
| auction | 24 | 120 | 67 | 15 | 1.127675864127 |
| decentralized | 24 | 120 | 64 | 14 | 1.109468505786 |
| greedy | 24 | 120 | 68 | 15 | 1.127675864127 |
| learned | 24 | 120 | 68 | 16 | 3.169043535526 |

The largest sufficient common factor is at most3.169043535526,outward to12
decimal places. Its nominal80s reference duration becomes at most
253.523482842056s. These are uniform slowings of fixed constructed curves,
not optimal replans or a claim that all interpolants need these durations.
The maximum relative factor-bracket width is below4.662e-9,well inside the
registered1ppm target. Exact rational factors and outward displays remain in
the [96fleet rows](cubic-reference-fleets.csv) and
[480vehicle rows](cubic-reference-vehicles.csv).

The [frozen protocol](../../../../successors/cubic-reference-v1/protocol.json)
selects internal tangents by averaging accepted one-sided ground derivatives
only between two active intervals. A knot adjacent to a stopped interval gets
zero derivative. Initial/final derivatives are zero. The unique cubic Hermite
connector then matches both positions and derivatives exactly. Acceleration is
bounded almost everywhere with finite one-sided limits;acceleration may jump
and finite jerk is not established. The rule uses future recorded intervals
and modes:it is an offline reference construction,not a causal controller.

This applies the source numerical speed cap to a new ground-space derivative
diagnostic. The old cap concerned stored commanded/air-relative velocity.
The new classification does not retroactively change that native contract or
establish any physical vehicle rating. Native completion,energy,collision,
obstacle,geofence,service,deadline,wind and latency results do not transfer to
the changed interior curve and schedule. No native mission was rerun on it.

The [derivation and worked example](../../../../successors/cubic-reference-v1/reference.md)
separate interpolation from timing. For p=3u²-2u³ over1s,peak speed is1.5
and peak absolute acceleration is6. With both numerical limits1,the smallest
uniform factor is sqrt(6);choosing1.5from speed alone is insufficient. In
general,if q_v is peak squared speed and q_a peak squared acceleration,
lambda^4=max(1,q_v^2/Vcap^4,q_a/Acap^2).

Each stored upper factor is rational and directly satisfies both scaling
inequalities. A fleet shares the maximum factor across all its vehicles.
Common slowing preserves relative positions at corresponding curve times,but
the new curves' pair separation has not been qualified. Dynamic timing against
task arrivals,deadlines,communication or wind changes and is not validated.

The [primary report](../../../../successors/cubic-reference-v1/results/study.json)
retains40,052complete Bernstein leaf cells and attained peak witnesses. The
[separate audit](../../../../successors/cubic-reference-v1/results/audit.json)
reconstructs76,800exact constraint solves and192,000five-point squared-speed
samples. It checks37,920C1joins,76,800acceleration endpoints and3,840scaling
inequalities. Independent vector hulls cover37,929segments;the remaining471
segments use471critical-root brackets from the pinned immutable Sturm backend,
configured at2^-80root width. All3,016stopped segments remain constant. The
[complete cover CSV](cubic-reference-cover.csv) exposes every leaf locator.

Original source replay,nominal curve construction and the written knot rule
are shared and explicit. The new peak kernel is absent from the audit process.
The Sturm implementation is reused accepted proof code,not a newly independent
implementation or formal proof assistant. Both runtimes reproduce study and
audit bytes exactly in four phase replays. Five FND-01 derived envelopes pass
15metadata/byte-integrity tamper checks;12altered full reports fail integrity
binding. FND and altered-report checks do not establish physical truth.

The source diagnostics retain20,920nonzero exact derivative joins,with maximum
jump norm bounded above by5.266075441648m/s. These include held-wind changes,
stops and binary64 distinctions;they are not observed aircraft impulses or
physical fault counts. Exact source polynomial endpoint closure residuals
remain in every vehicle row. Constructed curves close the recorded position
knots exactly;they are not copies of the old between-knot quadratics.

The [verification receipt](cubic-reference-verification.json) records25new
controls per runtime,16native unit/two clock-regression tests per runtime,
two native verifiers and the original48pilot/480main-slot latency-tape replay.
One pre-freeze test import collision and one postcapture integrity-utility
invocation failure are retained;neither changed scientific results. Frozen
files and first outcomes remain unchanged. The
[portfolio receipt](../../../../../docs/results/2026/11-19/cubic-reference-verification.json)
records178older owner files and the other23repository states preserved.

No physical coverage,closed-loop tracking,actuator/attitude allocation,finite
jerk,mission feasibility,new independent maps,measurements,hardware,flight
qualification or operating authority follows. Source export/fresh installation
remain storage-gated. No publication or recovered-laptop integration occurred.
The next step is a separately registered geometry/separation and schedule
check on the constructed reference,then a controller with declared disturbance,
sensing,actuation and tracking assumptions. Retiming alone does not close those
gates or remove the native learned-policy negatives.

