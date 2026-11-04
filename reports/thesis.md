# AE-04: civilian fleet coordination under bounded communication

Last updated: 2026-11-04

This is a synthetic computational study. It provides a reusable offline allocator,
simulator and evidence workbench. No aircraft, real site or provider is connected.
The result does not support choosing a learned policy over the tuned classical
auction. The local constraint filter reduces some risks but does not prevent all
collisions in this model, especially under dynamics and timestep changes.

## Question and method

Three classical policies (greedy, centralized one-round auction, sector-local
decentralized) and an empirically selected linear bidding policy receive matched
missions and fault streams. Task allocation, A* route planning, reciprocal local
avoidance, proposal validation and applied-motion measurement are separate. Each
classical priority exponent and the learned weights have eight configuration
opportunities on eight training cases. The learned card wins its training grid
with weights `[1, 0.25, 0, 0]`; this is task-specific policy learning, not an LLM.
Training scores do not establish generalization. No provider, tools, retries or
spend were used. The published model reference specifies all equations and units.

Training seeds 20..23 and pilot seeds 100..102 are separate from the frozen main
layouts 1000..1011. Corridor geometry, 64/256 fleets and selected communication
regimes are absent from training. The main sensitivity matrix deliberately
confounds several profile factors; it estimates conditional performance, not
separate causal effects of each environmental variable. Twelve independent seeded
task/start layouts are the statistical units conditional on three authored
geometry templates; fleet/fidelity variants are nested, not independent drones.
The three-map pilot gave heldout-size paired SD 0.02067 and a conservative
all-size SD 0.11669. Twelve layouts exceed the approximate 6.84-map planning count
for a 10-point halfwidth using the latter SD. That small pilot cannot establish
population power, representative physical coverage or rare-event reliability.

The main protocol freezes 480 episodes: 48 lightweight scenarios × four methods
plus four single-factor learned ablations, and 24 acceleration scenarios × four
methods. All 480 slots were attempted, with zero simulator exceptions. Planning
timeouts, rejected proposals, aborted missions, misses and collisions remain
observations, not excluded runs. Each episode lasts 80 simulated seconds, with a
two-second host planning acceptance limit and no retries. Runtime receipts retain
host timing separately from deterministic states. Reference timing comes from
serial Python 3.12.14 on an Apple M2 MacBook Pro, 8 cores and 8 GB RAM, running
macOS 26.5.2 on a shared host. Abstract serialized bytes are not wire measurements.

## Findings

H1 (decentralized minus auction maximum host-latency growth from 4 to 256) is
−0.000240 s, with adjusted 97.5% map interval [−0.115388, +0.103773] s. The sign
is unresolved. This serial reference implementation is not evidence of a real
distributed-compute speedup. Mission efficiency and transmission volume differ.

H2 (learned minus auction completion at unseen 64/256 fleets) is +0.010417
(+1.04 percentage points), adjusted interval [−0.018880, +0.046224]. It does not
meet the preregistered +0.05 threshold. The no-increase-in-collision condition
also fails descriptively: the learned arm has one collision episode among its
48 lightweight cases, while the auction has zero. No useful learned superiority
is established. Seen-size paired completion is −0.052083 [−0.140625, +0.007813];
the corridor subset is −0.059570 [−0.163086, 0]. These are conditional synthetic
comparisons with substantial failure and limited map diversity.

| Fidelity | Method | Episodes | Mean task completion | Collision pair-steps | Episodes with collision |
|---|---|---:|---:|---:|---:|
| Kinematic | Greedy | 48 | 0.3813 | 66 | 1 |
| Kinematic | Auction | 48 | 0.3441 | 0 | 0 |
| Kinematic | Decentralized | 48 | 0.4106 | 214 | 4 |
| Kinematic | Learned | 48 | 0.3232 | 39 | 1 |
| Acceleration | Greedy | 24 | 0.2813 | 2 | 1 |
| Acceleration | Auction | 24 | 0.3333 | 1 | 1 |
| Acceleration | Decentralized | 24 | 0.2552 | 107 | 4 |
| Acceleration | Learned | 24 | 0.2969 | 1 | 1 |

The full [analysis](main-v1/analysis.json) contains per-size/fidelity means and map
intervals for every primary metric, missing ratio counts, latency p95/worst values,
energy, bytes, deadlines and censoring; the [figure](main-v1/risk-completion.svg)
places completion beside observed collision risk. Overall means above do not
replace the stratified results. Zero-completion energy ratios are undefined and
counted. Unfinished makespans are censored at 80 s, never reported as observed
completion. Zero observed collisions applies only to these tested scenarios;
at 12 independent maps the exact one-sided 95% zero-event bound is about 22.1%,
conditional on the synthetic sampling assumptions, not an operational safety rate.

## Counterexamples and failure treatment

At 256 vehicles, the auction's 24-byte bid for each agent/task pair can consume
more than the 3 s observation-freshness window on a 100 kB/s abstract link.
The validator rejects the late proposal; the method completes no tasks in that
level here. This explains why a zero-collision method can do little useful work.
Greedy experienced six planning timeouts; all were counted. Delay/dropout and
localization can also trigger whole-plan rejection for geometry or insufficient
declared resources. Keeping an unexpired prior plan then holding is deliberate,
visible conservatism, not a hidden successful retry. Low battery/localization
stop abstractions abort missions; they do not prove a realizable landing.

The four learned ablations remove memory, local motion filtering, reciprocal
avoidance or injected communication faults separately. Detailed paired effects
and missing counts are in the analysis. The classical auction is the model-choice
comparison; tools and retries remain none/zero, so those ablations are
inapplicable. No high-level LLM candidate was selected: RQ3 remains untested,
though typed proposal rejection and fallback are implemented. The learned
allocator satisfies the spec's scoped learned/model-assisted comparator.

## Numerical verification and limitations

Independent Decimal calculations checked 220,800 representative vehicle-intervals
in 3,200 trajectory frames. Maximum absolute residual is 7.55e−15 Wh for energy
and 2.85e−14 m for the declared integrator, below the 1e−9 gates. All 480 rows
passed slot-count, acceptance-event and payload-binding consistency checks.
Analytic tests include swept crossings, broad-phase completeness, hover energy
and constant acceleration. This is representative independent formula checking,
not a second independently implemented flight model.

The separate 1/0.5/0.25 s refinement has energy changes below 0.65%, but discrete
completion and collision outcomes change. For the 8-vehicle learned case,
collision pair-steps are 29, 0 and 280 respectively; these counts have different
dt and must not be compared as unique accidents. This is strong evidence against
physical safety or timestep-independent collision conclusions. The synthetic
local filter has no collision-free guarantee. Chord-based separation, constant
altitude, low-order acceleration, isotropic noise, authored power coefficients,
abstract communication and instantaneous stop modes all limit applicability.

The next justified physical-fidelity step is to obtain independently validated
vehicle dynamics and a pinned, tested flight-stack adapter, then use convergence
and independent data to qualify collision and timing metrics. That is a separate
study/operating gate. No field operation, manufacturing or certification is
authorized. Model validation, LLM usefulness, user value and willingness to pay
remain unproven. Source replay is an installation-free gitless export on a second
existing interpreter, not a fresh-install or hosted-CI claim. Human scientific
review was deferred by explicit user instruction.

## Replay deviation and final proof boundary

The first Python 3.11 export passed unit tests and the CLI, then failed pilot
replay at event-list length in row 28. The original replay incorrectly remeasured
host latency instead of replaying that measured input. The corrected replay-v2
protocol leaves all original source/protocol/outcome/timing bytes unchanged,
validates their hashes, replays the recorded latency tape and recomputes every
assignment, trajectory, validation event and metric. Clock regression tests check
both the ≤2 s and >2 s outcomes and restoration of the normal clock afterwards.
The failed export and direct clock diagnosis are preserved in `docs/`.
This is deterministic trace replay under complete frozen inputs; it is not
independent timing replication, nor a fresh measurement of latency on Python 3.11.
The first revised export also exposed a harness-only issue: replacing the socket
class with a function prevented the standard-library SSL import used by mock
regression tests. Export v3 preserves the socket type while denying construction,
checks that denial explicitly and retains the failed v2 receipt. No simulation,
timeout threshold, outcome or numeric comparison was changed by that correction.
