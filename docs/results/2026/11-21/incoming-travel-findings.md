# Closing the two exposed serial task-count gaps

2026-11-21 · `ae04/incoming-travel/1.0.0` · reused authored source scenarios.

All 48 source count questions now have equal attained lower and certified upper
counts within the unchanged fixed-route, all-active serial service family.
The [study](../../../../successors/incoming-travel-v1/results/study.json)
tightens the two map-1006-n8 grid roles from 7..8 to exactly seven. The other
46 counts and every attaining service remain unchanged. There are still
38 complete and 10 partial witnesses, with 202 attained services across
240 task slots. No new flight, route search or service sequence was generated.

The [parent first outcomes](../11-20/task-cardinality-findings.md) retain their
original route-budget gaps. This successor changes the mathematical upper
certificate; it does not overwrite or reinterpret the old capped search.

## Why eight tasks cannot fit this family

For a rest-to-rest cubic leg of length L, the source speed and acceleration
limits require T >= 3L/(2V) and T >= sqrt(6L/A). Triangle inequality and the
sum of square roots extend both necessary inequalities to total route time
and straight endpoint distance, including routes with multiple rest stops.
Rounding upward to a quarter tick is valid because every source leg duration
is a quarter multiple.

Before each task, the serving vehicle must be at its initial site or a different
previously served task site. We allow every compatible initial vehicle and
every other task as a possible predecessor, including impossible choices.
The smallest endpoint approach time is therefore optimistic. Adding dwell
gives these necessary processing times in the two open grid roles:

| Task index | Incoming lower time (s) | Dwell (s) | Processing lower time (s) |
| --- | ---: | ---: | ---: |
| 0 | 5 | 2 | 7 |
| 1 | 0 | 2 | 2 |
| 2 | 0 | 2 | 2 |
| 3 | 5 | 2 | 7 |
| 4 | 0 | 2 | 2 |
| 5 | 6 | 2 | 8 |
| 6 | 6 | 2 | 8 |
| 7 | 5 | 2 | 7 |
| Total | 27 | 16 | 43 |

The unchanged localization-loss cutoff is 35 s. Serial services cannot fit
43 s of even optimistic processing into that horizon. The accepted seven-task
witness reaches 35 s and remains separately reconstructed, so the maximum
is seven in each grid role. The full subset relaxation also retains release
times, finish deadlines and the hover-only all-vehicle energy horizon.
It has 245 feasible subsets and maximum cardinality seven in this scenario.

This is a necessary bound, not a realizable relaxed route. It allows conflicting
predecessors and drops geometry, reservations and motion energy. Source travel
starts at or after release; pre-release repositioning, temporary parking,
parallel service or selective flight would change the family. The derivation
is in the frozen [reference](../../../../successors/incoming-travel-v1/reference.md).

## Verification and preserved evidence

The first study and [separate audit](../../../../successors/incoming-travel-v1/results/audit.json)
pass. Complete study/audit replays on Python 3.11 and 3.12 reproduce the exact
scientific bytes. Twenty-eight authored mathematical/model controls pass per
runtime. The checker uses integer square/fourth-root ceilings rather than
binary search and a backward last-job recurrence rather than forward subset
extension. It verifies all 1,446 origin comparisons and 3,120 subset slots.

All 48 accepted attaining witnesses are read back through the parent's separate
orientation-BFS geometry and polynomial-energy APIs: 202 services, 202 selected
route contexts, 168 nonzero minimal legs, 40 zero edges, 1,204 pair projections,
240 task records and 240 full-fleet vehicle ledgers. The earlier complete upper
search is hash-bound accepted evidence; it was not executed again. Source,
Fraction arithmetic, the written derivation and accepted geometry APIs are
shared. This is not a formal program proof or independent physical validation.

Ten native checks also pass: 16 unit and two replay-clock controls per runtime,
480 main slots with 220,800 representative vehicle intervals, 48 pilot/480 main
recorded-latency replays, the unchanged analysis and native FND contract checks.
The original host latency tapes are replay inputs, not new timing measurements.

Four complete [count](incoming-travel-counts.csv), [job](incoming-travel-jobs.csv),
[origin](incoming-travel-origins.csv) and [subset](incoming-travel-subsets.csv)
tables retain 4,734 rows and 25,764 cells. Sixteen actual scientific-report
alterations are refused. Six derived FND-01 artifacts have 18 payload,
producer and unit refusals; their integrity does not establish scientific or
physical truth. The [owner receipt](incoming-travel-verification.json) records
final readbacks and preservation checks.

The first development-capsule write failed because its new date directory was
absent; its unit outputs were not persisted and are not counted. The root
[setup refusal](../../../../../docs/results/2026/11-21/incoming-travel-setup-refusal.json)
is retained. Attempt 02 supplies the actual passing control evidence. No frozen
scientific failure or modified old source resulted.

The first closure attempt refused the registry's reference to its not-yet-created
owner receipt. No receipt had been written. The root
[closure refusal](../../../../../docs/results/2026/11-21/incoming-travel-closure-refusal-01.json)
is retained; final sealing permits only that exact pending self-reference and
then requires a fresh fully consistent inventory after the owner receipt exists.

## Applicability and next question

These 24 scenarios, 12 maps, 120 tasks and 48 grid roles are reused authored
inputs. The two grids are not independent trials. Complete offline source
knowledge remains, and no online/native/learned-policy advantage is established.
Task count alone is bounded; time, energy, priority and covered area have no
optimality claim. Partial witness energy remains prefix-only.

The next substantive class extension should separately declare route choice,
temporary parking or parallel service, while preserving these fixed-family
maxima as comparators. Physical sensing, wind, tracking, actuator, fault/landing
and energy calibration remain open. Source export and fresh installation are
storage-gated; no installation, new empirical body, hardware, operating
authority, publication or recovered-laptop merge follows. The full portfolio
goal remains active.
