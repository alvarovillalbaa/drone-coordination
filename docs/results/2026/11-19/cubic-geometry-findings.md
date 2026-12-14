# Static geometry after the C1 reference construction

All96exposed source slots and both curve families are retained. There are
599,040decisions,or299,520paired comparisons. Every paired classification is
unchanged between the native quadratics and accepted C1 cubic reference.
No source query remains unresolved. This is a null result about these four
finite-model classifications,not equality of the actual curves or their
minimum distances.

| Metric | Queries per curve family | Native violations | Cubic violations | Clear to violation | Violation to clear | Cubic unresolved |
| --- | --- | --- | --- | --- | --- | --- |
| geofence | 38400 | 5080 | 5080 | 0 | 0 | 0 |
| obstacle | 38400 | 818 | 818 | 0 | 0 | 0 |
| collision | 111360 | 111 | 111 | 0 | 0 | 0 |
| separation | 111360 | 939 | 939 | 0 | 0 | 0 |

For either curve family,29of96cases respect all four static geometric
conditions throughout the reference;67contain at least one modeled violation.
Intervals are not unique accident episodes or independent statistical trials.
The four metrics are separate diagnostics and their violation counts are not
added into a physical accident total. No empirical error or vehicle-body
coverage is established.

The [frozen protocol](../../../../successors/cubic-geometry-v1/protocol.json)
uses strict pair distances below the original collision/separation thresholds.
Geofence boundaries are inclusive. Obstacles are closed rectangles expanded
by the native-rounded0.6axis pad;boundary contact is forbidden. This square
padding is not a calibrated circular body or the source filter's extra
localization allowance. Each vehicle-step has one obstacle-union query,
regardless of how many source rectangles it contains. All stopped vehicles
remain part of the geometry.

As a tangency control,x=(u-1/3)^2,y=0 touches the closed rectangle
[-1,0]x[-1,1] at a nondyadic time. The bounded primary correctly withholds
clearance in that authored control. A nonnegative fence margin can permit
the same zero. The [method and worked example](../../../../successors/cubic-geometry-v1/reference.md)
explain why closed contacts and strict exclusions need different checks.
The absence of unresolved source cases does not remove this general limit.

The [primary report](../../../../successors/cubic-geometry-v1/results/study.json)
retains every decision in complete uint16tapes and every rational violation
time in interned pools. Its [independent audit](../../../../successors/cubic-geometry-v1/results/audit.json)
verifies585,144whole-interval clear queries and13,896exact violation points
across both families. It reconstructs153,600axis bounds,including2,971critical
root brackets. Seventy-four exact polynomial nonnegativity checks use
squarefree multiplicities and Sturm counts of odd roots;518point samples
independently reconstruct those pair polynomials. Obstacle checks include
16boundary-root brackets,24root-free cells and16root-cluster covers.
All480parent cubic coefficient hashes are reproduced with the separate
constraint solver.

Source replay,written geometry,the tape codec and the immutable old exact
division/Sturm backend are shared explicitly. The new primary numerical code
and parent Hermite kernel are absent from the audit process. This is a
separate numerical certificate,not a formal proof assistant or physical
validation. New native-control counts are not edits to the older frozen
continuous-motion/chord outcomes. Native endpoint-closure limitations remain.

The [count CSV](cubic-geometry-counts.csv) retains768slot/domain/metric rows.
The [transition CSV](cubic-geometry-transitions.csv) retains all3,456cells,
including every zero. The [full query CSV,gzip](cubic-geometry-all-queries.csv.gz)
decodes all599,040queries and witnesses:25,916,652uncompressed bytes stored
in1,754,951bytes. Both existing interpreters check the exact decoded content;
the stored archive bytes are separately bound. No source trajectory corpus
was copied.

A positive common uniform slowing is only a reparameterization of these
fixed references. Corresponding pair distances and static set membership
are identical,so it cannot remove the67cases' static geometric violations.
The statement does not rerun wind,task arrivals,deadlines,service,energy or
communication against a new clock.

Joining the accepted parent kinematic proofs gives28of the29geometrically
clear cases within the numerical caps at the original rate. The remaining
case,map-1000-n2-p0-acceleration/decentralized,has a sufficient factor
18446744073709679915/18446744073709551616. Its relative change is below1e-12
and arises in the exact finite-coefficient comparison;no physically meaningful
slowing is inferred. All29can satisfy the joined static-reference/cap
conditions under their parent common factors. This still does not establish
mission feasibility:interior paths,velocities and dwell/energy calculations
changed,and the reference uses future source modes.

The [verification receipt](cubic-geometry-verification.json) records28controls
per runtime,four exact study/audit replays,12whole-report integrity refusals
and five FND-01 derived artifacts with15metadata/integrity refusals.
The original16unit/two clock-regression tests per runtime,two native verifiers
and48pilot/480main-slot recorded-latency replay pass. Source export/fresh
installation remain storage-gated;no environment was installed. The
[portfolio receipt](../../../../../docs/results/2026/11-19/cubic-geometry-verification.json)
records215older owner files and the other23repository states preserved.
The parent curves,speed/acceleration results,native learned-policy negatives
and earlier failures remain unchanged.

The next numerical step is geometry-aware reference planning for the67failed
fixed paths,followed by an explicit schedule check. Physical body/error
coverage,closed-loop tracking,actuator/attitude allocation,finite jerk and
operating authority still require separate evidence. There are no new
independent maps,measurements,hardware,publication or recovered-laptop merge.

