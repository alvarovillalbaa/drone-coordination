# AE-04: nominal clearance and bounded tracking discrepancy

Date: 2026-11-18. The [tracking-ball successor](../../../../successors/tracking-tube-v1/README.md)
evaluates whole-interval pair clearance under explicit additive error bounds.
It replays the same 96 acceleration slots, 12 exposed map seeds and original
measured planning-latency tapes. No assignment, trajectory, avoidance rule,
training card or original outcome changes.

## Question and conditional model

For an active vehicle, double integration of bounded discrepancy gives a
position-error ball of radius `P+V*t+A*t²/2`. Stopped vehicles retain only P,
under the existing stationary-obstacle abstraction. The four nested cards are
authored sensitivity inputs, with no measured coverage or probability meaning.

| Card | P (m) | V (m/s) | A (m/s²) | Active radius after 1 s (m) |
|---|---:|---:|---:|---:|
| Nominal | 0 | 0 | 0 | 0 |
| Small | 0.05 | 0.05 | 0.10 | 0.15 |
| Medium | 0.25 | 0.10 | 0.25 | 0.475 |
| Large | 1 | 0.20 | 0.50 | 1.45 |

The source interval is 1 s; its original collision and separation thresholds
remain 1 m and 2.5 m. For relative nominal position r and combined error radius
R, the exact quartic `dot(r,r)-(d+R)²` determines clearance for the declared
balls. Nonnegativity over the whole interval proves the conditional distance
at least d. A negative rational point demonstrates ball overlap with the
strict exclusion distance, not a new nominal or physical collision.

The [reference](../../../../successors/tracking-tube-v1/reference.md) derives
this bound directly and records the limited research context actually read:
the abstract of Haddad and Halder's
[integrator reach-set paper](https://arxiv.org/abs/1909.12498v3). Its full text,
reach-set formulas and controller proofs are not imported.

## Results

All 111,360 nominal pair intervals are retained. Crossing four cards and two
thresholds gives 890,880 checks. There are no unresolved primary or independent
classifications in this matrix. The zero card reproduces the prior nominal
continuous counts exactly.

| Card | Ball-overlap pair intervals, 1 m | Previously clear intervals losing the 1 m guarantee | Ball-overlap pair intervals, 2.5 m | Previously clear intervals losing the 2.5 m guarantee |
|---|---:|---:|---:|---:|
| Nominal | 111 | 0 | 939 | 0 |
| Small | 257 | 146 | 943 | 4 |
| Medium | 585 | 474 | 970 | 31 |
| Large | 990 | 879 | 1,572 | 633 |

Counts refer to pair intervals, not unique encounters, independent samples or
accidents. Larger cards never recover a witnessed clearance loss. The small
card already removes some nominal guarantees; this is sensitivity to the
chosen bounds, not an estimate of real collision risk or evidence that a
different allocation policy performs better.

Errors are locally reanchored at every tick as an explicit assumption. Actual
sensor updates, packet ages and whole-mission error histories are not inferred.
The relaxed balls do not enforce original total-acceleration, speed, controller,
obstacle or disturbance-coupling constraints on the perturbations. An overlap
can therefore overapproximate physically reachable behavior. Controllers are
not rerun under perturbed observations; completion and energy are not corrected.

## Verification and preservation

The exact-rational Bernstein method uses nonnegative cell coefficients to
establish clearance and exact negative-point witnesses for overlap. Its resource
caps retain indeterminate cases rather than treating exhaustion as clearance.
A broad-phase AABB includes the largest error radius over the entire interval.

The separate audit reconstructs all 96 rows and checks 76,800 quadratic axis
bounds, 883,916 broad-phase predicates, 34,820 polynomial coefficients,
6,367 negative rational witnesses and 597 unpruned clearances through derivative
roots and Sturm minimum bounds. Shared replay, curve validation, rational
arithmetic and the written error model limit independence. This is numerical
and mathematical model evidence, not an independent aircraft validation.

Twenty-three authored T2 controls pass on Python 3.11 and 3.12. Four exact
socket/DNS-denied phase replays reproduce the primary and audit results on both
runtimes. All 960 original latency observations are consumed; 640 previously
retained frames and all 96 complete nominal trace hashes match. No fresh host
timing replication is claimed.

Analysis reads back 11,616 grouped predicates and 10,816 CSV fields. Ten
in-memory provenance or physical-claim forgeries are refused per runtime.
Seven new FND-01 envelopes and three tamper refusals check local structure and
integrity. The existing native envelope generator is also evaluated with its
writer replaced by exact-byte comparison, preserving all 14 existing files.

Native checks are recorded in [their receipt](tracking-tube-native-checks.json).
Original scientific code, outcomes, learned-candidate negative conclusions,
latency tapes and previous failed export attempts remain preserved. Native
pilot/main replay uses recorded timing; source-export and fresh-install proof
remain unexecuted under Storage Guard (16.3 GiB free versus 34.0 GiB required).

See the [analysis](tracking-tube-analysis.json), [per-slot table](tracking-tube-slots.csv),
[aggregate table](tracking-tube-totals.csv) and [verification](tracking-tube-verification.json).

## Next evidence boundary

Physical tracking-error bounds need synchronized, rights-cleared trajectory,
velocity, sensing and disturbance observations, with a justified update model.
Closed-loop behavior under those errors needs a separate registered simulation
or validation study. The current result establishes neither physical coverage,
operational separation, probability of collision, 6-DoF flight validity nor
authority to operate vehicles. The broader research goal remains active.

