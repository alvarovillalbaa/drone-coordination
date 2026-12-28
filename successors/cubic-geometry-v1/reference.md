# Static geometry of the accepted C1 reference

The [parent construction](../cubic-reference-v1/reference.md) fixes every
source position knot and selects offline tangents. This successor does not
change that reference or its speed/acceleration proofs. It asks whether its
continuous geometry has the same classification as the old native quadratic
control. Both families are exposed,conditional finite-coefficient models.

For two degree-at-most3curves p_i(u),p_j(u),strict threshold violation is
g(u)=||p_i(u)-p_j(u)||²-d²<0. Its degree is at most6. Geofence membership
requires four degree-at-most3coordinate inequalities to remain nonnegative.
Collision and separation use their separate source thresholds;neither is
silently equated to a body diameter. The inclusive fence uses native-rounded
0.6 and size-0.6 bounds. Each source obstacle becomes a closed rectangle with
native-rounded0.6axis padding. This L-infinity inflation is a numerical
diagnostic,not a calibrated circular vehicle or the local filter's extra
localization allowance. All vehicles,including stopped ones,remain obstacles.

Bernstein basis weights are nonnegative and sum to1. Thus the smallest and
largest control values enclose the polynomial over a cell. All nonnegative
controls certify g>=0;an exact negative point proves strict violation.
Dyadic de Casteljau subdivision covers unresolved cells. For a closed rectangle,
a strict axis gap certifies an entire curve subcell outside;an exact contained
point proves contact/intersection. Depth/node limits retain UNRESOLVED rather
than promoting possible contact to clearance. Obstacles are counted as one
union condition per vehicle-step. A fence boundary is allowed;an obstacle
boundary is forbidden. These differing conventions are intentional.

For example,a path x=(u-1/3)²,y=0 touches the closed rectangle[-1,0]x[-1,1]
only at u=1/3. No finite dyadic point sampling is guaranteed to hit that point.
The primary may withhold qualification. For the same polynomial as a fence
margin,the contact is allowed because the margin is nonnegative. Strict and
closed conditions therefore cannot share an unchecked tangency shortcut.

The separate audit builds scalar axis extrema from endpoints and critical
roots,using exact monotonicity where available. It checks every violation
point directly. For a nonzero real polynomial g,nonnegativity on[0,1] is
equivalent to nonnegative endpoints,a positive nonroot interior sample,and
the absence of odd-multiplicity roots in(0,1). A real zero of odd multiplicity
changes sign;an even-multiplicity zero does not. Exact rational GCDs separate
squarefree factors by multiplicity. The product of odd factors is counted by
Sturm variations after removing endpoint roots. This certifies nonnegative
polynomials even when a tangent zero is irrational. The zero polynomial is
handled separately. No root-location approximation is needed for this test.

For closed obstacle clearance,the audit isolates roots of all four boundary
polynomials. Between roots,the inequalities cannot change truth values,so one
rational sample determines the open cell. Around each merged root cluster,
rational coordinate enclosures must have a strict axis gap. Endpoints are
checked separately. A cluster that cannot be separated is not silently cleared.
The numerical primary is absent from the audit process. Source replay,curve
definitions,the tape codec and old exact division/Sturm routines are disclosed
shared components;this is not a formal proof assistant.

If every vehicle uses the same positive constant lambda,p_i,new(t)=p_i(t/lambda).
The normalized curve parameter is a bijection over each interval. Pair distances
and membership in static rectangles/fence therefore have exactly the same
classification. Slowing the curve for speed/acceleration limits does not change
these geometric results. Violation durations would scale by lambda,but this
study does not estimate them or validate a new mission clock.

For context,the [CMU-hosted Bernstein chapter](https://www.cs.cmu.edu/afs/cs/user/glmiller/public/computational-geometry/15-852-F06/Handouts/CAGD-chapter5.pdf)
describes domain subdivision,and [FLINT's squarefree factorization note](https://fredrikj.net/fdoc/html/algorithms/polynomials/squarefree.html)
explains separation by multiplicity. These mathematical sources do not validate
the source maps,vehicle limits or uncertainty. The explicit finite algorithms
and written sign/geometry argument above own this study's numerical claims.

The full decision tape retains every query and witness;the gzip CSV decodes
all599040entries. Counts are interval classifications,not independent trials
or accident episodes. Original native outcomes and old measurement results
remain unchanged. Physical body/error coverage,tracking,actuator allocation,
dynamic geometry,task deadlines,energy,wind response and operating authority
need separate evidence. The parent reference also uses future source modes;
checking it does not create an online controller.
