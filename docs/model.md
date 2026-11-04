# Model, contracts and evidence boundary

Last updated: 2026-11-04

Scenario adapter `ae04-scenario-v1` uses horizontal local ENU metres at a declared
constant altitude (20 m in generated cases). Positions/velocities have two
components; altitude is not a simulated degree of freedom. IDs are unique;
vehicle timestamps are monotonic seconds, covariance is an isotropic scalar in
m², SoC is a fraction, payloads are camera/thermal and mode is explicit.
The JSON interface rejects nonfinite numbers, unsupported frames/classes,
invalid bounds and excessive workloads. Only stationary multirotor initial
states are supported. Tasks have point geometry, arrival/deadline seconds,
priority, payload, service seconds and represented coverage in m². A completed
task represents a nonoverlapping survey cell (64 m²) or inspection patch (16 m²),
not measured imagery quality. Dataset recipes and runtime caps are in source.

The hierarchy is assignment → deterministic four-neighbour A* → reciprocal
repulsion → local constraint filter → simulated vehicle. The centralized auction
sorts all feasible bids and assigns each vehicle/task once; it is not a globally
optimal solver. Greedy visits vehicle IDs in order. Decentralized assignment
restricts tasks to four static x sectors and exchanges local claims; a serial
Python implementation measures reference compute, not real parallel hardware.
Classical priority exponents and learned bidding weights receive the same eight
configuration opportunities on the same training cases. Learned features are
scaled direct travel time, negative priority, negative reciprocal slack and
battery depletion. Derivative-free empirical policy selection maximizes training
completion minus 0.01 Wh/task and twice the collision-episode indicator. This is
a small task-specific learned policy, not a pretrained model or an LLM. Feature
definitions, candidate weights, selected weights and every training score are
published. A memory term preserves previous assignments; it never accesses
future tasks. Memory/filter/reciprocal/communication ablations change one factor.
Model choice ablation uses the tuned classical auction. Tool and retry policies
are fixed at none/zero, so their ablations are inapplicable.

Every eight simulated seconds an allocator sees current noisy positions and
only arrived tasks. All methods use the same deterministic dropout/noise stream.
Task deadlines/geometry are declared mission knowledge; future arrivals are
hidden. Global communication delay/dropout affects each policy. Serialization
adds bytes/100,000 seconds; central auctions transmit 24 bytes per pair bid plus
64 per vehicle, greedy transmits 64 per vehicle plus 32 per assignment, sectors
transmit 32 per vehicle plus 32 per assignment. These are abstract payload byte
budgets, not measured wire traffic. The communication ablation removes injected
delay/dropout, retains byte serialization. Each proposal has a two-second host
compute limit, no retries and zero external calls. Compute latencies use the
host's monotonic performance clock, include path generation and are kept outside
deterministic outcomes. No method gets a larger budget after timeout.

Plan contract `ae04-plan-v1` contains assignment version, ENU, observation cutoff,
expiry, task/waypoint mappings and declared Wh. Delivery is quantized upward to
the next simulator tick. The validator independently checks current timestamps,
IDs, capabilities, completed/expired tasks, waypoint segments, conservative
route energy, arrival deadline, reserve and declared resource totals. A plan older
than 3 s, future-dated or expired is rejected in full; no silent partial repair.
Each acceptance/rejection records checks/reasons. Applied trajectories are
revalidated at each local step; an older plan is usable only until its expiry.
Rejection or communication loss retains the unexpired prior plan, then holds.
Low SoC (≤0.15) and localization loss terminate motion in an explicitly
unsupported vertical landing abstraction; this mode is not a landing controller.
Holding is valid only for the declared multirotor abstraction. End-to-end mission
failure and abort metrics include these cases. A controlled landing mode may
instantaneously zero velocity; acceleration bounds concern active flight only.

Kinematics: p' = p + (v_command + wind) dt. Acceleration adapter:
Δv = clip_norm(v_command − v, a_max dt), v' = v + Δv,
p' = p + (v + v') dt/2 + wind dt. Braking target speed is bounded by
sqrt(2 a_max distance). Reciprocal repulsion shares near-pair corrections equally;
it is a simple reciprocal baseline, **not ORCA**, and has no collision-free
guarantee. Geometry uses axis-aligned obstacles inflated by vehicle radius plus
localization allowance. Pair filtering checks swept segment distances and asks
both agents to brake. Coupled rejections, acceleration and wind can still violate
constraints. The measurement layer independently counts them; it never projects
positions back into feasibility. Dynamics are constant-acceleration within a
step; the collision metric uses a chord approximation, with step refinement
reported separately. No 6-DoF aerodynamics, rotor control or certified separation.

Energy per active step is (180 + 2 |v|²) dt/3600 Wh in the generated fixtures;
capacity is 20 Wh. These authored coefficients are not aircraft measurements.
The route gate conservatively uses maximum speed power and route time; actual
energy includes idle hover, avoidance and failed work. Service completes only
inside 1.5 m at speed ≤1.5 m/s for the declared dwell time before the deadline.

Primary metrics all retain the scheduled episode denominator. Completion is
completed/scheduled tasks; energy/completed task is undefined at zero completion
and reported with that missing count. Energy and deadline misses retain all
failed tasks. Makespan is last completion when all tasks finish, otherwise right
censored at 80 s. Coverage is completed/total represented area. Worst/p95 host
planning latency, bytes, rejections, aborts, collision-pair steps, separation-pair
seconds, obstacle/geofence steps and fallbacks are separate metrics. Swept
broad-phase bounds cannot omit collision/separation pairs; nearest-distance
distributions are explicitly right censored at 5 m. `min_separation_m` is the
minimum among broad-phase candidates; null means none were within that search,
not infinite physical separation. Pair-step counts are not unique accidents.
All simulated vehicles remain obstacles after stopping. These are hypothetical
synthetic experiments, without empirical calibration or flight qualification.

Replay v2 treats original host planning latencies as measured exogenous inputs,
just like communication fault observations. It substitutes the simulation's
clock reference only during replay, checks its digest, consumes every clock
sample and recomputes every decision and state. This preserves actual timeout
outcomes. It never copies an expected assignment/result into the simulator or
raises a live deadline. Fresh-clock execution can produce different timeout
outcomes on another interpreter/host; the failed first export is preserved.
Deterministic baseline assignment and aggregate trace replay are established
under identical complete inputs, not a promise of identical future host timing.
