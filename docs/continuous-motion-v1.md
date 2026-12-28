# Continuous-motion measurement successor

Status: version `ae04-continuous-motion/1.0.0`, recorded and replayed 2026-11-16.
The successor measures relative quadratic motion within the original
constant-acceleration intervals. Original chord measurements, source, studies
and recorded planning-latency tapes remain unchanged.

The reproduced interval starts at `(9, 11)` m with velocity `(2, -4)` m/s and
ends at `(11, 11)` m with velocity `(2, 4)` m/s after one second at acceleration
`(0, 8)` m/s². A stationary second vehicle is at `(10, 10)` m. The original
chord metric gives minimum separation 1 m, while the declared quadratic path
passes through the second vehicle at half a second. At a 0.5 m threshold, the
analytic inside-threshold duration is `sqrt((sqrt(2)-1)/2)` seconds. The first
state is reachable from rest in a preceding supported integration step.

The existing [model reference](model.md) already labels chord collision
measurement as approximate. This is a quantified limitation and a new
measurement version, not evidence of physical aircraft safety or an invalidated
empirical study. The extension will use bounded all-pair comparisons for the
2/8-vehicle acceleration cohort, with explicit numerical root/duration bounds.

The study recomputes all 96 original acceleration slots using the
original source, cases, allocator cards and exact measured latency tapes.
Original actions/events/aggregate metrics must match; newly computed traces
support additional continuous-motion measurements. No original outcome is
used as an execution decision. Recorded latency replay is not fresh host timing.
No physical vehicle, service, new dependency or hardware qualification is involved.

The exact-rational model uses the finite binary-float `p0`, `v0`, `v1`, wind and
duration values. Its active path is
`p(u)=p0+(v0+wind)dt*u+(v1-v0)dt*u²/2`, `0≤u≤1`. Landed vehicles stay stationary
under the source's instantaneous-stop abstraction. The recorded endpoint must
close to within 1e-9 m; the largest observed residual is 7.364e-15 m. The reported
polynomial bounds exclude even this closure discrepancy, physical model error,
sensor uncertainty and metrology. Square-free Sturm root counts retain repeated
roots, and rational bisection isolates roots to at most 2^-40 normalized time.
Interval arithmetic and outward float conversion bound minima and strict
threshold durations. Resource/range failures refuse the affected audit; an
unresolved tangency stays indeterminate rather than becoming a clearance claim.

All 96 slots completed with zero audit failures: 7,680 frames, 38,400 vehicle
intervals and 111,360 pair intervals. Of these, 6,384 required polynomial measurement
and 104,976 were conservatively pruned using curve bounds including axis extrema.
Every original non-frame outcome matched (discrete exact; float tolerance
`2e-11*(1+max(abs(a),abs(b)))`), along with 640 originally retained frames and 960
latency observations. The newly recomputed full traces have per-slot SHA256
digests in the results, rather than duplicating the original data or storing
large trace copies. Twelve original maps remain twelve maps; this creates no
new independent experimental units or fresh host timing measurements.

The actual cohort retains 111 collision-threshold and 939 separation-threshold
pair intervals, exactly the original counts, with no new or lost threshold
violations and no indeterminate pair intervals. The analytic crossing above
remains a counterexample to the chord approximation; it was not a newly
observed event in these 96 slots. Across the cohort, the largest absolute
difference between all-pair chord and continuous minimum separation is 0.141903 m
(`map-1009-n2-p1-acceleration`, auction, tied with other arms). Continuous strict-threshold
occupancy sums to [107.23527779813685, 107.23527779814594] collision pair-seconds and
[920.201518580112, 920.2015185801502] separation pair-seconds. Original values 111
and 939 pair-seconds count a whole one-second interval whenever its chord crosses
the threshold. These definitions differ; the smaller occupancy measure is not
evidence of improved avoidance, fewer unique accidents or aircraft safety.

The [protocol](../successors/continuous-motion-v1/protocol.json),
[source/input freeze](../successors/continuous-motion-v1/freeze.json),
[results](../successors/continuous-motion-v1/results.json.gz),
[receipt](../successors/continuous-motion-v1/receipt.json),
[analysis](../successors/continuous-motion-v1/analysis.json) and
[verification](../successors/continuous-motion-v1/verification.json) are canonical.
Original `experiments/`, `results/`, model code and replay-clock code are unchanged.
The implementation and tests stay outside the original scientific-file globs.

Read-only verification, without installation or result rewriting:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/continuous-motion-v1/src python3.12 -m unittest discover -s successors/continuous-motion-v1/tests
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3.12 successors/continuous-motion-v1/scripts/audit_study.py check-bindings
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3.12 successors/continuous-motion-v1/scripts/audit_study.py summary
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3.12 successors/continuous-motion-v1/scripts/audit_study.py replay
```

`motion_curve()` constructs validated exact-rational curves from source interval
inputs; `measure_pair()` consumes those curves. Polynomial helpers operate on
the resulting rational coefficients. `audit_frames()` validates a complete
supported acceleration trace before measurement. The runner checks the full
registered original matrix before selecting the declared 96-slot cohort and
retains any slot failure. `freeze` and `run` are one-time recording commands;
they refuse an existing freeze or result. A scientific source change needs a
new version with prior evidence retained.

The source-export gate remains unverified in this turn: Storage Guard measured
4.1 GiB free against a 30.0 GiB reserve requirement for a bounded 0.02 GiB export
preflight. No archive, copy, environment or installation was made to bypass
that refusal. Existing historical source-export receipts remain historical.
The next action is to rerun the guarded original export and create a bounded
successor source-export replay only when the storage reserve is available.
Any proposal to change avoidance/filter behavior or curved obstacle/geofence
checks requires its own versioned experiment; this successor only measures.
