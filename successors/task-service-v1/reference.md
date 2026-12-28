# Task service reference contract

All 24 canonical acceleration scenarios and all 120 canonical tasks are retained.
Four new fixed priority rules cross grids of 8 and 4 m: 192 plans, 960 task slots.
These rules are task ID, earliest deadline, highest priority, and earliest
predicted completion. Their exact tie keys are frozen in service_planner.py.
They are not implementations of the four native policies or a fair online
comparison. Original outcomes, latencies and learned weights are not inputs.
Scenario geometry and vehicle/task information are shared with the audit.

At each decision, enumerate every arrived, unserved task and every vehicle.
Reject in order: expired deadline, unsupported payload, failed fixed roadmap,
late finish, whole-fleet energy overflow. Keep every candidate reason and route
certificate. Select the minimum frozen rule key among feasible candidates.
One vehicle moves at a time; all others hover. Vehicles may serve several tasks.
The prior serial-roadmap producer supplies a direct edge or deterministic BFS
path on the fixed grid. It never parks an agent temporarily or moves agents
simultaneously. Its geometry includes the native 0.6 m padded rectangles and
fence, with exact rationals of the original binary64 padded bounds. Stationary
vehicles reserve closed squares of half-width separation. Target occupancy can
block service. No family refusal proves arbitrary-motion impossibility.

Each edge follows p(u)=p0+delta*(3u²-2u³), u in [0,1]. Rest joins are C1;
acceleration may jump. Minimal quarter-second leg durations satisfy
9D²/(4T²)<=V² and 36D²/T⁴<=A². The audit obtains quarter ticks by exact square
and fourth roots, separately from the producer's doubling/bisection. Orientation
and Euclidean projection proofs reuse the accepted prior geometry checker;
the audit does not import either planner. Dwell at the exact task site with zero
velocity lasts the full source service interval. Release, finish deadline and
the minimum of horizon and declared localization-loss cutoff apply explicitly.
This ideal ground-point reference omits wind, estimation, tracking, actuators,
communication and physical fault handling. No aircraft safety claim follows.

For vehicle i, I_i=integral |v_i|² dt=sum 6D²/(5T), in m²/s. The primary energy
ledger is E_i(t)=(hover_w*t+move_coefficient*I_i)/3600 Wh. The audit squares and
integrates the velocity polynomial independently. Every vehicle pays hover for
travel, dwell and explicit waiting, even if never selected. Usable energy is
capacity*(initial_SOC-0.15), using exact source binary64 values. Terminal equality
is accepted; no continued flight after that boundary is claimed. Nonnegative
power makes terminal energy a bound for the whole checked prefix. This is a
continuous authored power law, not native discrete SOC replay or cell chemistry.

If no ready candidate is feasible, wait only to the next task release, provided
cutoff and every vehicle's reserve permit that wait. Otherwise stop and retain
all incomplete tasks. COMPLETE means all tasks finish by the checked prefix end;
PARTIAL has null completion time. Partial energy is only prefix energy and must
never be compared to full-mission energy. No landing or post-prefix resource
claim is invented. A service-only lower bound ignores travel: recursively
T=max(T,release)+service in release order. The audit uses the equivalent maximum
release-plus-suffix-service formula. Exceeding cutoff or any hover-only budget
certifies full-service impossibility within this all-active serialized class.
Unused-agent landing or parallel service would change that class.

Capture freezes code and protocol before the first complete matrix; the source
cohort and old endpoint results were already exposed, so this is retrospective,
not external preregistration or new confirmation. Frozen first outcomes remain.
