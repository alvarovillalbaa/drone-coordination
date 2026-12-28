# Incoming travel as a necessary serial-service resource

The source family is the [accepted count model](../task-cardinality-v1/reference.md).
One vehicle moves at a time, only to serve a previously unserved task. Every
route is a finite concatenation of quarter-second rest-to-rest cubic legs.
Source constraints and complete offline task knowledge stay unchanged.

For a leg of length L and duration T, its cubic velocity and acceleration
maxima give T >= 3L/(2V) and T >= sqrt(6L/A). For several legs, total time
is at least 3 sum(Li)/(2V) and sqrt(6/A) sum(sqrt(Li)). Triangle inequality
and sum(sqrt(Li)) >= sqrt(sum(Li)) imply both inequalities with endpoint
distance in place of path length. The least quarter tick satisfying them is
therefore a necessary lower bound even for a detour with several rest stops.
It is not a route-feasibility or minimum routed-time certificate.

Immediately before serving task j, its selected vehicle is at its own initial
site or a different previously served task site. We allow every compatible
vehicle's initial site and every other task site as a predecessor. This adds
impossible predecessor choices and therefore can only lower the approach time.
We exclude j itself: a service-only, unique-task sequence cannot already have
served j. A different literal site at the same coordinates still gives a valid
zero lower bound. Payload absence excludes a task; predecessor assignment,
payload, occupancy and reachability restrictions are otherwise relaxed.

Let pj be this incoming lower time plus source dwell. For any selected sequence,
each actual finish is no earlier than the recursively scheduled relaxed finish
max(previous finish, release_j)+pj. Travel starts at or after release in this
source family; pre-release repositioning would change that family. The
induction holds with voluntary waiting and with repeated vehicle use. Every
actual full-fleet energy includes all-vehicle hover and nonnegative motion;
dropping motion gives a necessary common terminal-time cap. Source cutoff and
individual finish deadlines remain. Exact subset DP retains the earliest
relaxed finish for every subset. It dominates later finishes because all
remaining constraints improve with earlier time. The largest feasible subset
cardinality is an upper bound on every source-family sequence.

The minimum of this bound and the accepted parent upper remains an upper.
Existing attaining witnesses give the unchanged lower. Equality identifies
the task-count optimum within the source family, including partial optima;
it does not improve an executed policy or provide an eight-task plan from
an optimistic relaxed schedule. Timing, energy, priority, area and arbitrary
motion have no optimality claim.

The separate checker computes endpoint ticks with integer root ceilings and
checks both the admitted and preceding ticks. Its scheduling recurrence selects
the last job of each subset rather than extending forward prefixes. It
reconstructs every accepted selected route, timing and polynomial energy
ledger with the parent's separate orientation geometry API. The new primary
study/bounds and old primary planner are absent from the audit process.
Source data, Fraction arithmetic, written proof and accepted geometry APIs
are shared; this is not a formal program proof or physical validation.

All old count gaps, learned-policy negatives, latency tapes and export failures
remain immutable. New findings concern reused authored inputs. Physical
disturbance, sensing, tracking, actuator and fault/landing evidence remain open.
