# Maximum task count in the fixed serial-service family

2026-11-20 · `ae04/task-cardinality/1.0.0` · offline authored reference study.

The new [protocol](../../../../successors/task-cardinality-v1/protocol.json)
retains all24source acceleration scenarios,12maps,120tasks and both8/4m grids.
It bounds completed task count using feasible service witnesses and recursive
upper certificates. Source padded geometry,canonical direct/BFSroutes,C1legs,
payloads,dwell,deadlines,localization-loss cutoff and full-fleet hover/motion
energy remain as in the [parent](../11-19/task-service-findings.md).

The [study](../../../../successors/task-cardinality-v1/results/study.json)
closes46of48finite-family count questions and retains two gaps. There are38
complete witnesses and10partial witnesses. Of those partial cases,eight have
proved family maxima:six admit zero tasks and two admit exactly two. The other
two retain attained7and upper8. The48roles retain240task slots,202attained
services and a204sum of certified uppers;these are catalogue totals,not
independent physical trials or a population estimate.

| Source case,each grid separately | Best parent rule | New attained count | Certified upper | Result |
| --- | ---: | ---: | ---: | --- |
| map-1009-n8-p1 |7/8 |8/8 |8 |Exact within family |
| map-1006-n8-p6 |7/8 |7/8 |8 |Open route-budget gap |
| map-1004-n8-p4 |2/8 |2/8 |2 |Exact partial maximum |
| map-1004-n2-p4 |0/2 |0/2 |0 |Exact zero maximum |
| map-1007-n2-p7 |0/2 |0/2 |0 |Exact zero maximum |
| map-1007-n8-p7 |0/8 |0/8 |0 |Exact zero maximum |

For map-1009-n8-p1 the new witness completes all eight tasks by62.5s in both
grids,where all four earlier rules stopped at seven. Completion time is a
feasible witness value,not a minimum-time claim. Across the192paired old-rule
roles,the new attained count equals170old counts,exceeds21by one and one by
two. This repeats the same48new witnesses against four rules;it is not23new
independent services or observations. The finer-grid task_id loss previously
seen in map-1003-n8-p3 does not persist at the attained maximum:both grids now
have full witnesses there. No general grid-monotonicity result follows.

The open map-1006-n8-p6 roles each exhaust8,192unique route queries after992
expanded states. Their source cutoff is35s. The relaxed release/dwell bound
still allows eight tasks;the checked geometric search attains seven. The
certificate retains81OPENleaves across these two roots. The protocol resource
limits were not increased,and neither gap is called infeasible or optimal.
All original192reference outcomes and their175incomplete task records remain
unchanged. New partial full-completion times stay null;energy covers only the
checked prefix,without a partial-versus-full-mission energy saving claim.

The family is explicit:one vehicle moves at a time,only to complete a task,
using the pinned canonical route at current stationary positions. No alternate
path,temporary parking,parallel service or landing is allowed. For a fixed
task/vehicle sequence,left-shifting each start to max(previous finish,release)
preserves geometry/motion energy and weakly improves deadlines and hover cost.
Thus earliest sequences cover this family's feasible cardinalities. A subset
scheduling relaxation ignores future travel/reservations but retains incurred
motion energy,all-fleet hover reserves,releases,dwell and deadlines. It gives
admissible count uppers;relaxed feasibility is not an executable route.

The new planner knows the complete task/release list offline and can wait
voluntarily for a future task. The parent rules select only arrived tasks.
Count improvements therefore combine possible search and information advantage;
they do not isolate an online algorithm effect or establish native/AI-policy
superiority. Task priority,area,makespan,energy,communication and compute latency
are not optimized. Zero or partial maxima concern this finite class,not
arbitrary-motion or physical-flight impossibility.

The [independent audit](../../../../successors/task-cardinality-v1/results/audit.json)
imports neither new search/study nor old primary route/planner code. It
reconstructs17,493canonical route contexts with orientation geometry,rechecks
20,788minimal-leg/polynomial-energy/C1joins and149,760Euclidean pair projections,
and rebuilds68,058backward scheduling labels. All8,968proof states and51,632
branch actions remain,including refusals. The final tree contains6,978BOUND,
1,909BRANCH and81OPENnodes. All785selected parent services and202new witness
services are reconstructed,with240winning task rows and240vehicle ledgers.
Sources,world construction,pinned geometry/leg APIs,Fraction arithmetic and
the written model are shared explicitly;there is no independent arithmetic
library,proof assistant or physical validation.

Complete [count](task-cardinality-counts.csv),[task](task-cardinality-tasks.csv),
[vehicle](task-cardinality-vehicles.csv),[baseline](task-cardinality-baselines.csv),
[route](task-cardinality-routes.csv),[node](task-cardinality-nodes.csv) and
[action](task-cardinality-actions.csv) tables retain78,813rows and686,407cells.
Twenty authored controls per runtime and four exact study/audit replays pass.
The [corruption controls](task-cardinality-negative.json) distinguish eight
whole-report/header/route refusals from four focused actual-proof-node refusals;
the latter are not complete replays. Seven derivedFND-01artifacts and21tamper
refusals pass. The [verification](task-cardinality-verification.json) binds all
readbacks and preservation evidence.

Ten current native checks retain16unit plus two replay-clock tests per runtime,
48pilot/480main original-latency replays,220,800independent representative
vehicle intervals and13nativeFND-01envelopes/three tamper refusals. Measured
latency tapes are reused,not regenerated;the original learned-policy negative,
refinement collision counts and failed export lineage remain unchanged.
Source export/fresh installation stay storage-gated at4.7GiBfree versus34GiB
required;no dependencies,environments or large source copies were created.

A setup naming collision temporarily replaced an older root helper belonging
to propulsion. The prior-hash preflight rejected it before the new scientific
stage ran. Its exact original bytes were restored to the canonical SHA256;
the new work uses task-cardinality throughout. The
[incident record](../../../../../docs/results/2026/11-20/task-cardinality-name-collision.json)
retains the failed preflight and changed root-helper mtime,without claiming
unchanged metadata for that root file. Old scientific code/outcomes were not
changed. Other23repository statuses and96Git identity fields are preserved.

Next:resolve the two count gaps only under a separately frozen question if
useful;then distinguish route choice,temporary parking,parallel service and
supported selective-airborne assumptions. Sensing,wind,tracking,actuation,
fault/landing behavior and independent physical observations remain needed
before flight inference. No hardware,operating authority,publication,new map,
measurement or recovered-laptop merge follows. The portfolio goal stays active.
