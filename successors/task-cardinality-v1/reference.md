# Feasible cardinalities and recursive upper certificates

The [parent contract](../task-service-v1/reference.md) owns physical dimensions,
closed square reservations,padded obstacles,C1cubic legs,quarter-second minimum
durations,positive dwell and all-fleet hover/motion energy. Source scenarios
are authored T2fixtures. No new physical coefficients,empirical flight or
source measurements enter this extension. All24scenarios,120tasks and192old
ideal references remain immutable and exposed.

## Precisely bounded family and information

An action selects an unserved task and compatible vehicle. Other vehicles stay
at their current sites. The selected vehicle follows the exact pinned direct
edge or deterministic BFSroute on the chosen8/4m grid,then completes the whole
dwell at the exact task site. It does not visit an arbitrary parking waypoint,
change the route rule,split service or move concurrently. An arbitrary task
subset may be served in any order,with any vehicle permitted by the payload.
The entire source task/release/deadline list is known offline;future arrival
knowledge is not supplied to the parent arrived-task rules or native policies.
The new count comparison therefore does not isolate search from information
advantage or establish fair online/native superiority.

For a fixed task/vehicle sequence,positions after each completed service are
fixed and route/motion increments depend only on those positions. Starting
each leg at max(previous finish,release) is no later than any feasible schedule
for the same sequence. It weakly improves finish deadlines and reduces or
preserves every vehicle's hover cost,without changing motion increments.
This left-shift induction proves that extra idle time cannot improve attainable
count within the declared static,nonnegative-power class. Earliest-sequence
enumeration therefore covers its feasible cardinalities. It does not cover
time-varying geometry,cooling,weather,charging or parallel/landing alternatives.

Every parent selected sequence is independently replayed under left shifting.
Its selected canonical routes match and service starts/finishes cannot worsen.
Trailing unproductive waits may disappear;old energy and prefix-end results are
not relabeled. Incumbents maximize completed task COUNT only. Earliest seed end
and lexicographic rule break initial witness ties;no minimum-time/energy claim
is made. A partial witness has null full-completion time and prefix-only energy.

## Relaxed scheduling upper bound

At a prefix with time t and incurred motion integrals I_i,the source ledger is
E_i(T)=(H*T+C*I_i)/3600Wh. Ignore all FUTURE motion energy and travel. For
H>0 the remaining all-active horizon is bounded above by

```text
Tcap=min(source_cutoff,min_i((3600*budget_i-C*I_i)/H)).
```

For H=0 only source cutoff remains,conditional on already valid incurred
energy. Retain only unserved tasks with some compatible payload and a statically
clear goal. Excluding a goal inside a closed padded obstacle or outside the
fence is necessary for this family;stationary-agent conflicts remain relaxed.
Drop assignment conflicts,reservations and all travel. Exact subset DP finds
the earliest completion of each remaining subset using release,dwell and finish
deadlines under Tcap. The primary extends feasible prefixes;the audit chooses
the last job of each subset. A smaller finish dominates larger finishes in
this relaxation because all remaining constraints improve with earlier time.
The largest feasible subset cardinality plus already completed tasks is an
upper bound on the original family. Relaxed feasibility is not a route plan.

## Full action enumeration and retained open bounds

At a branch node enumerate every unserved task times every vehicle. Retain
payload/static-goal/time/route/energy refusals and every feasible successor.
Use the upper bound above for pruning;never remove a feasible action by a
priority heuristic. A node can always stop and retain its completed count.
The node upper is therefore the maximum of that count and all child uppers.
Leaves pruned by a valid relaxation use that upper. Deterministic expanded-
state/route caps retain OPENleaves with the same upper,not infeasibility.
Root equality between attained count and upper proves finite-family optimality;
otherwise the gap remains explicit. Previously explored subtrees may be
replaced by a sufficient BOUNDleaf in the final certificate;all route contexts
queried during search remain and receive independent checking.

The audit imports neither new search/study nor old primary route/planner code.
It reconstructs each canonical BFSwith separately written orientation geometry,
rechecks closed cuts/paths,uses parent independent root-based minimal-leg and
polynomial-velocity energy APIs,and rebuilds every transition and all-fleet
ledger. It checks the complete recursive proof and every retained task/vehicle
row. Sources,world construction,pinned geometry/leg APIs,Fraction arithmetic
and the written model are shared explicitly. This is exact numerical/algebraic
certificate checking,without an independent arithmetic library or proof assistant.

Count is not priority,covered area,makespan,energy,online computation or
communication performance. Fixed grid roles are not independent maps. No
arbitrary-motion impossibility,physical energy/flight calibration,closed-loop
tracking,safety qualification,hardware or operating authority follows. All
native original-latency replay outcomes,learned-policy negatives and failed
export lineage remain unchanged. Fresh installation/source export remain
storage-gated,and recovered-laptop data remain unmerged.
