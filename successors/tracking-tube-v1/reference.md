# Conditional tracking balls and a continuous polynomial test

The nominal owner supplies the exact-rational quadratic ENU curve in normalized
time u on each interval of duration dt. For an active vehicle, assume additive
discrepancies with Euclidean bounds P on initial position, V on initial velocity
and A on acceleration discrepancy. Direct double integration gives

```
error(t) = error_p0 + t*error_v0 + integral((t-s)*error_a(s), s=0..t)
norm(error(t)) <= P + V*t + A*t²/2.
```

This follows from the triangle inequality and integration of t-s. No probability
distribution, covariance calibration or independence in a statistical sense is
assumed. Independently selectable per-vehicle balls form a relaxed pointwise
error family. It can overapproximate physically reachable errors because the
original total-acceleration, speed, controller, terrain and coupled disturbance
constraints are not reimposed on the perturbations.

Stopped vehicles retain the source's stationary-obstacle abstraction and only
their position-error ball P. Velocity and acceleration discrepancy terms apply
to active curves only. The cards reset at the start of every source interval.
This is an authored local reanchoring assumption, not evidence of actual sensor
updates, packet age or a consistent unobserved whole-mission error history.

For a pair, let r(u) be relative nominal position and R(u) the sum of its two
error radii. For positive separation threshold d,

```
g(u) = dot(r(u),r(u)) - (d+R(u))².
```

The worst pointwise distance over the two balls is max(0,norm(r)-R).
Consequently `g>=0` throughout [0,1] establishes distance at least d for this
ball family throughout the interval. A rational point with `g<0` demonstrates
ball overlap with the strict exclusion distance. It does not show a collision
of the nominal trajectories or physical feasibility of a perturbation.
Equality is admitted as clearance under the owner's strict distance<d metric.

The primary constructs an exact rational quartic and converts it to Bernstein
coefficients. Nonnegative coefficients certify nonnegativity over a cell.
De Casteljau subdivision at its midpoint gives exact child coefficients.
Any negative rational point is an overlap witness. If the registered node/depth
caps are reached without a witness or complete cover, retain INDETERMINATE.
A quadratic-curve AABB may establish clearance early only after adding the
largest combined radius over the whole interval to the largest threshold.

The separate audit reconstructs quadratic axis bounds and polynomial
coefficients by component convolution. It checks overlap witnesses directly
with exact rational Horner evaluation. For non-pruned clear cases it bounds
the minimum at endpoints and all derivative roots using the frozen parent's
square-free Sturm isolation. Its root width is at most 2^-40. An unresolved
independent minimum stays explicit; it cannot become a confirmed clearance.
The two methods share the written nominal/error model, rational arithmetic,
source replay and nominal-curve validation. This is not a full formal checker.

The zero card must reproduce every prior nominal continuous threshold status.
Larger cards are nested componentwise. An overlap witness under a smaller card
is also an overlap under every larger card; robust clearance cannot increase
as the declared balls expand. These are deterministic comparisons on the same
12 exposed maps, not new independent trials or a policy-ranking experiment.

Research context: the abstract of Haddad and Halder's
[The Convex Geometry of Integrator Reach Sets, v3](https://arxiv.org/abs/1909.12498v3)
discusses integrator reachable sets under bounded control. Only its abstract
was read. We do not import its formulas or claim to reproduce its reach-set
volume, diameter, proofs, experiments or a collision-avoidance controller.
The elementary bound and polynomial test above are derived here.

Bounds apply to the declared finite-coefficient curves. The source endpoint
closure discrepancy, metrology, rotor dynamics, wind identification and physical
tracking-error coverage remain separate. No obstacle/geofence correction,
new control policy, operational separation, flight qualification or authority
is supplied. Failure to certify a ball family is not a new accident count.

