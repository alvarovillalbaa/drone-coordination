# A single error epoch and whole-time discrepancy witnesses

This study changes the uncertainty assumption of the exposed
[per-tick tracking balls](../tracking-tube-v1/reference.md). The nominal source
and controller stay unchanged. The old reset is an authored sensitivity model,
not a demonstrated observation update. We compare it against one initial
uncertainty epoch without updates.

For each vehicle, assume additive two-dimensional error with
norm(e0)<=P, norm(v0)<=V and norm(a(t))<=A over the full 80 s horizon:

```
e(t) = e0 + t*v0 + integral((t-s)*a(s),s=0..t)
norm(e(t)) <= P + V*t + A*t^2/2.
```

The pair radius is B(t)=2P+2Vt+A t². Within a source step t=t0+dt*u,
its coefficients are (2P+2Vt0+A t0², 2Vdt+2At0dt, A dt²).
The old local radius uses 2P+active*Vdt*u+active*A dt²*u²/2 with
active in {0,1,2}. Nonnegative budgets and t0>=0 make the new pointwise
radius at least the old radius. Local overlap witnesses therefore remain
overlap witnesses, and expanding nested cards cannot restore clearance.

Nominal stopping is deliberately not evidence that unmodeled drift disappears.
The cumulative error equation continues across all ticks and nominal stops.
This does not model physical landing contact or assert that a stopped real
vehicle accelerates: its error dynamics are unspecified by the original
reference, so this is an explicit conservative additive family. Known physical
arrest or synchronized observations would justify a different registered family.

For nominal relative quadratic r(u) and strict exclusion distance d>0,
g(u)=dot(r(u),r(u))-(d+B(t0+dt*u))² is a quartic. Nonnegative g throughout
the step certifies conditional separation for the declared error family.
An exact negative point loses this guarantee. Quadratic AABB extrema and the
largest full-step B permit conservative pruning. Exact Bernstein covers certify
nonnegativity; a distinct coefficient reconstruction and derivative/Sturm audit
verify nonpruned decisions. Equality stays clear under the owner's strict metric.

## Why one negative point admits a consistent additive error history

At witness time T let r be nominal relative position, q=dot(r,r), and B=B(T).
If q<d², the zero error already witnesses the strict threshold. Otherwise,
q<(d+B)² implies B>sqrt(q)-d. Select a rational vector w parallel to r with
norm(w)<=1 such that norm(r-B*w)<d. If B²>=q, w=r/B works exactly. Otherwise
use w=r/H where rational H>=sqrt(q) is sufficiently close. The registered
dyadic upper-square-root construction checks both inequalities with rationals;
failure to resolve within its precision budget is retained.

For the entire horizon choose vehicle0 errors
e0=-P*w, v0=-V*w, a(t)=-A*w and the negatives for vehicle1.
These fixed coefficients obey all three Euclidean discrepancy budgets.
Their relative error at T is -B(T)*w, attaining the strict threshold.
They define continuous error position and velocity across all ticks, with
constant discrepancy acceleration, even when nominal metadata changes.
An independent checker verifies coefficient norms and the exact contact identity.

Each stored witness is one complete additive error history. Different reported
overlap opportunities may require different histories; pair-interval counts are
not simultaneously attained collision totals or independent statistical samples.
The nominal finite-coefficient source can itself use instantaneous stops and
small endpoint closure discrepancies; adding a smooth error does not remove
those limitations or qualify real vehicle dynamics.

## Worked sensitivity without a source mission

Take the unchanged small card P=V=1/20 and A=1/10. Pair radius is 0.3 m at
the end of a one-second active local interval, but 11.1 m at global time 10 s.
Two nominally stationary reference points 4 m apart clear d=1 m locally.
At T=10, choose w=r/B: norm(w)=4/11.1<1 and the perturbed pair coincides.
The same bounded coefficients were in force from the initial epoch; no reset
or discontinuous error jump was needed. This is an exposed authored control,
not a new observed encounter.

## Scope and independence

Source replay, bookkeeping, the written model and history construction are
shared. The audit separately constructs axis extrema and coefficients, then
checks every exact overlap point and uses the pinned owner Sturm routine for
clearance. Reconstructing certificate selection permits exact digest comparison;
it is not presented as an independent proof of that shared traversal algorithm.
No new trajectory corpus, map, empirical error campaign or controller tuning
is introduced. Real total acceleration/speed, wind correlation, controller
response, terrain, geofence, sensing/packet age and physical coverage remain
outside the additive family. No flight qualification or operating authority follows.
