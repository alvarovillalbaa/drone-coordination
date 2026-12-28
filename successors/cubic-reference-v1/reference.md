# Continuous-velocity reference and uniform slowing

The [native model](../../docs/model.md) holds wind constant per step and may
zero velocity in its unsupported landing abstraction. The accepted nominal
quadratics can have derivative jumps at joins and tiny binary64 endpoint
closure residuals. Adding smooth tracking error does not remove either feature.
This study constructs a different offline reference,without editing those
curves,source modes,outcomes or the earlier error families.

Use each recorded position p_j as an exact rational knot. Set the initial and
final ground derivatives to zero. At an internal knot average the accepted
left/right ground derivatives if both intervals are active;use zero otherwise.
Every stopped interval has equal endpoint positions and two zero derivatives,
so its new cubic is constant. The rule anticipates future intervals and stops;
it is not available as a causal flight controller.

For u in[0,1],duration h,displacement D=p1-p0 and selected derivatives v0,v1:

```
p(u)=p0+h*v0*u+[3D-h(2v0+v1)]u²+[-2D+h(v0+v1)]u³.
v(u)=p_u(u)/h; a(u)=p_uu(u)/h².
```

The four endpoint constraints give the unique cubic. Exact common positions
and derivatives make the full reference C1. Acceleration is affine on each
step and its Euclidean norm is convex,so its peak is attained at a one-sided
endpoint. Acceleration may jump at a knot;there is no velocity impulse,but
finite jerk and C2 motion are not claimed.

Squared speed is a quartic. Its Bernstein coefficients bound its value over
a cell by the convex-hull property. Dyadic subdivision retains a full cover;
attained rational samples give a lower bound. An independent audit solves the
endpoint constraints anew,reconstructs the quartic by five-point interpolation,
and bounds it by the convex hull of the quadratic velocity's vector controls
or by the old immutable Sturm/critical-root backend. That backend and source
replay are explicitly shared accepted code;the primary peak kernel is absent
from the audit process. These checks are numerical proof,not a formal assistant.

Let q_v=max||v||² and q_a=max||a||². Under uniform slowing by lambda>=1,
the same curve has peak speed² q_v/lambda² and peak acceleration²
q_a/lambda⁴. Therefore its smallest common uniform slowing satisfies

```
lambda⁴=max(1,q_v²/Vcap⁴,q_a/Acap²).
```

The lower/upper q_v certificates and exact q_a give necessary/sufficient
dyadic bounds on lambda. The selected rational upper factor is checked directly
against both limits. The fleet factor is the maximum across its vehicles.
This is minimal only within uniform slowings of the fixed cubic reference.
It is not a time-optimal replan or proof that another interpolant needs slowing.

For a source-free worked example,take p0=0,p1=1,v0=v1=0,h=1.
Then p=3u²-2u³,peak speed=3/2 and peak absolute acceleration=6.
At numerical speed and acceleration caps1,the minimal uniform factor is
sqrt(6),not3/2. Scaling by3 slows it enough for both bounds,but changes its
duration from1s to3s. A pair of successive such segments is C1 while their
accelerations need not join continuously.

[Lynch and Park's trajectory-generation introduction](https://modernrobotics.northwestern.edu/nu-gm-book-resource/9-1-and-9-2-point-to-point-trajectories-part-1-of-2/)
distinguishes a geometric path from its time scaling and derives velocity and
acceleration by the chain rule. It supplies context only;all cubic and bound
formulas above are derived for this study. No robot actuator-feasibility result
from that source is transferred to these vehicle fixtures.

Applying the source numerical speed cap to ground derivatives is a new
diagnostic;the old cap applied to stored commanded/air-relative velocity.
The new interior geometry and schedule require fresh collision,obstacle,
geofence,deadline,dwell,energy,latency and wind-response checks. None of the old
mission scores transfers merely because position knots are preserved. Physical
metrology,closed-loop tracking,force/attitude allocation and operating authority
remain absent. All source join counts include exact binary64 distinctions and
must not be called measured impulses or aircraft failures.
