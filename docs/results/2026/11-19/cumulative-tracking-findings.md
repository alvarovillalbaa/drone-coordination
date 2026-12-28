# Tracking clearance depends strongly on the error epoch

Removing the per-second uncertainty reset eliminates the conditional 1 m
clearance of 90,693 previously clear pair intervals under the unchanged small
card. All 96 source trajectories, measured planning-latency tapes and earlier
outcomes are retained. This is a comparison of two authored error families,
not new nominal collisions, observed accidents or evidence that either card
covers physical flight errors.

The [protocol](../../../../successors/cumulative-tracking-v1/protocol.json),
[derivation and full-time witness construction](../../../../successors/cumulative-tracking-v1/reference.md),
[source binding](../../../../successors/cumulative-tracking-v1/source-binding.json),
[first study](../../../../successors/cumulative-tracking-v1/results/study.json) and
[independent audit](../../../../successors/cumulative-tracking-v1/results/audit.json)
own the scientific evidence. The [analysis](cumulative-tracking-analysis.json)
and [verification receipt](cumulative-tracking-verification.json) bind the tables,
checks and preserved source ownership. The freeze precedes the new matrix;
it is local registration, not external preregistration or an empirical holdout.

## Two uncertainty assumptions on the same reference

The earlier local family starts a new position/velocity/acceleration-error epoch
at every tick. Stopped nominal vehicles retain only their position-error ball.
That reset was explicitly an authored assumption, not an observed state update.
The new family has one initial epoch and per-vehicle Euclidean budgets P,V,A:

```
e(t) = e0 + v0*t + integral((t-s)*a(s),s=0..t)
norm(e(t)) <= P + V*t + A*t^2/2
pair radius B(t) = 2P + 2V*t + A*t^2.
```

Both ticks and nominal stops leave this error history intact. This does not
model landing contact or reimpose the original vehicle's total speed,
acceleration, terrain, geofence or controller constraints on perturbations.
It asks what the declared additive model permits without a justified update
or arrest mechanism. Real observations or identified physical arrest could
support a narrower successor family.

All 111,360 pair intervals are checked in both domains, under the same four
cards and both original thresholds: 1,781,760 classifications. Every one of
the 96 old ordered-certificate hashes and all local status/pruning counts match.
The zero card retains exactly 111 nominal 1 m and 939 nominal 2.5 m strict
threshold intervals. There are no indeterminate primary or independent cases.

Each column below counts pair intervals, with denominator 111,360. The lost
column counts intervals clear under the local card but overlapping under the
cumulative card. These correlated intervals are not independent trials.

| Card | Pair radius at 80 s (m) | Local overlaps, 1 m | Cumulative overlaps, 1 m | Local clear lost, 1 m | Local overlaps, 2.5 m | Cumulative overlaps, 2.5 m | Local clear lost, 2.5 m |
| --- | --- | --- | --- | --- | --- | --- | --- |
| nominal | 0 | 111 | 111 | 0 | 939 | 939 | 0 |
| small | 648.1 | 257 | 90950 | 90693 | 943 | 91861 | 90918 |
| medium | 1616.5 | 585 | 98918 | 98333 | 970 | 99401 | 98431 |
| large | 3234 | 990 | 103189 | 102199 | 1572 | 103438 | 101866 |

For comparison, the small card's pair radius at the end of one active local
second is only 0.3 m. Its large mission-end radius is a consequence of integrating
the same authored acceleration-error budget over 80 s, not a measured drift
prediction. All three nonzero cumulative cards admit at least one overlap in
every source slot at both thresholds. This is not a policy-ranking experiment.
The [1,536 slot rows](cumulative-tracking-slots.csv) and
[16 totals](cumulative-tracking-totals.csv) retain every domain/card/threshold.

## Full-time error histories, rather than disconnected position choices

A first cumulative overlap per slot/card/threshold has a stored rational
history. A single direction w with norm(w)<=1 defines vehicle0 coefficients
(-P*w,-V*w,-A*w) and their negatives for vehicle1. These same initial and
constant-acceleration coefficients apply throughout the horizon, including
across all source ticks and nominal stop metadata. The exact witness checks
all three budgets and the strict pair-distance identity at its reported time.

There are 599 such histories, including 23 zero-error witnesses already present
under the nominal card. Each history is valid within the additive mathematical
family. Different examples can require different histories and cannot be summed
as simultaneously attained accidents. Nominal stop and endpoint-closure
limitations remain; a smooth error does not validate the original flight model.

As a postcapture example, `map-1000-n2-p0-acceleration`, greedy, small card first
reports a cumulative 1 m overlap at t=14 s. Its nominal relative distance at
that instant exceeds 21 m. The fixed error coefficients yield attained distance
between 0.313 and 0.314 m; the exact squared distance is enclosed by
[0.097978, 0.097979] m². The direction norm squared lies in [0.999999, 1.000000].
The full source slot has no local small-card 1 m overlap. The exact rational
coefficients remain in the study and the analysis example; these are authored
additive histories, not measured trajectories or qualified aircraft commands.

## Verification and the remaining physical question

The primary reuses the bound owner Bernstein/de Casteljau certifier. A separate
numerical implementation reconstructs radii by interpolation, quadratic axis
extrema and component convolution. It matches the complete ordered decisions
and coefficient digests, checks 595,174 exact negative witnesses, and verifies
1,607 nonpruned clearances using derivative/Sturm bounds. It checks 76,800 axis
bounds, 1,184,979 broad-phase predicates, 2,983,905 polynomial coefficients and
all 599 full-time history coefficient/contact identities.

Source replay, bookkeeping, the history constructor and written model are
shared. The certificate-selection traversal is reconstructed for byte-exact
digest comparison; the separate negative-point/Sturm check provides the
additional numerical verification. This is not a proof assistant or independent
physical validation. Error coverage and total actual-vehicle feasibility remain
unverified even when an additive witness is attained.

Twenty-five exposed T2 controls pass in Python 3.11 and 3.12. Four exact
primary/audit phase replays pass. Twelve complete-report audit-preflight
mutations are refused; the full source reconstruction is separately replayed,
not rerun for each mutation. Six FND envelopes pass raw-integrity/structure
checks and reject 18 tampered envelopes. FND does not validate the physics.

Current native checks pass: 16 units and two clock-regression controls in each
runtime, both native verifiers, actual 48-slot pilot and 480-slot main
recorded-latency replay in Python 3.12, original analysis and 13 FND envelopes.
The earlier learned-policy negative result, source-export failures and original
studies remain unchanged. There is no new host-timing replication, map,
independent physical observation, controller, hardware run or operating authority.

Storage Guard reports 13.5 GiB free against 34 GiB required at start. This work
uses existing runtimes and bounded in-place evidence. Source export and fresh
installation remain unexecuted; no environment, archive or source-tree copy
was created. Recovered laptop data remains uninspected and unmerged.

The next scientific step is to identify observation timestamps, packet age,
error coverage, disturbance correlation and controller response, then register
an error-history/update model that those observations justify. Per-tick reset
and unlimited uncorrected drift are sensitivity endpoints; neither supplies
operational separation guarantees for physical vehicles.
