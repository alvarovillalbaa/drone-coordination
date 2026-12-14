# Endpoint-preserving serial references

The [previous geometry study](../cubic-geometry-v1/reference.md) found67fixed
references with a modeled spatial violation. An exposed intake shows57already
have an invalid final endpoint;39have compatible endpoints,including10with a
bad old interior. No interpolation can remove a violation at a required
endpoint. This protocol therefore retains both necessary endpoint refusals
and constructive search on the same96retrospective requests. It does not
silently replace bad endpoints by task sites or infer missing mission intent.

The roadmap is finite:four-neighbor lattice vertices plus both exact source
endpoints and their visibility links. Static obstacles use the unchanged
native-rounded0.6rectangle expansion and inclusive fence. While vehicle i
moves,all others hold either their source or final position. Closed squares
of halfwidth d around those points conservatively exclude Euclidean distances
below d. A path outside each square is safe for the stated pair-distance
diagnostic,but a refused square can contain a point outside the true disk.
The numerical body/error model is not physically calibrated.

A subset mask determines all stationary poses. Moving one uncompleted vehicle
from start to final creates a successor mask. Future feasibility depends on
that mask,not on the chosen connecting path,because no other vehicle moved
and all endpoints are at rest. Search is acyclic. A positive certificate is
an order and a valid graph path for each move. A negative certificate is a
closed set of masks containing zero but not the full mask:every possible next
move either has no roadmap path or leads to another mask in that set.

For a failed single-vehicle graph query,a closed vertex set containing the
start but not goal proves failure if every outgoing candidate edge is
inadmissible. A blocked required graph endpoint is another finite-family
certificate. The audit reconstructs vertices/edges and checks those cuts by
independent orientation geometry. It does not import or repeat the planner's
clipping/search implementation. This proves failure only in the registered
one-move serial family. For example,two vehicles swapping endpoints cannot
move first into an occupied goal;temporary parking can solve that different
problem. NO_SERIAL_ROADMAP must never be called physical impossibility.

Each geometric leg uses s(u)=3u²-2u³. It is monotone over[0,1],covers exactly
the straight segment,and has zero endpoint speed. For duration T and squared
leg length D²,peak speed² is9D²/(4T²) and peak acceleration² is36D²/T⁴.
Select the smallest positive integer quarter tick satisfying both bounds.
The audit checks those inequalities and that the preceding tick fails. Legs
join at rest;acceleration may jump. Global time is their exact sum. No clock,
wind or energy simulator is replayed on the new schedule.

As a worked timing control,a1m leg with V=A=1needs T>=sqrt(6),rather than
the1.5s speed-only bound. The smallest quarter tick is2.5s. If a point is
on a forbidden closed obstacle at the required final time,no such duration
or route can repair that endpoint. These are distinct refusal mechanisms.

The4m lattice contains the8m vertices,and each admissible coarse grid edge
splits into fine edges. Endpoint visibility links remain. Thus route existence
is nested,but durations need not be:extra stops can cost time. Neither route
length nor total arrival time is optimized by the chosen reachability search.
Arrival<=80s is a reported reference-horizon comparison,not a task,deadline,
service,resource or native-mission feasibility claim.

[LaValle's roadmap discussion](https://msl.cs.uiuc.edu/planning/node259.html)
distinguishes graph accessibility from completeness,and
[Lynch and Park's cubic time scaling](https://hades.mech.northwestern.edu/images/0/0c/MR-tablet-v2.pdf)
gives the rest-to-rest third-order profile. These are mathematical context;
the explicit family/cut and timing arguments above own this study. No physical
robot guarantee or general continuous-space completeness is transferred.

Only the endpoint request is preserved;intermediate task visits and all
mission scores can change. Real sensing/disturbances,actuators,attitude,
finite jerk,energy and fault/landing semantics need separate evidence. The
old source studies remain unchanged,including all failed tasks and negatives.
