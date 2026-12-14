# Task service and whole-fleet prefix energy

Date: 2026-11-19. Status: complete local retrospective synthetic reference study.
Whole-portfolio goal: active. Canonical [contract](../../../../successors/task-service-v1/reference.md),
[protocol](../../../../successors/task-service-v1/protocol.json),
[study](../../../../successors/task-service-v1/results/study.json),
[audit](../../../../successors/task-service-v1/results/audit.json),
[analysis](task-service-analysis.json) and [verification](task-service-verification.json).

The previous endpoint references did not preserve task visits. This successor
constructs new visits to the original task sites, zero-velocity service dwell,
release/deadline checks, and continuous energy charged to every vehicle for
the entire checked prefix. It retains 24 canonical acceleration scenarios,
120 distinct source task records, four new fixed priority rules and two grids:
192 plans and 960 repeated task slots. The 12 exposed source layouts are reused;
these are not 192 independent trials or newly collected data. This is not a native-policy
comparison, online-controller result or physical mission qualification.

| New rule | Grid m | Plans | Complete | Partial | Zero completion | Completed tasks | Necessary bound failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| task_id | 8 | 24 | 16 | 8 | 3 | 97/120 | 3 |
| task_id | 4 | 24 | 16 | 8 | 3 | 96/120 | 3 |
| earliest_deadline | 8 | 24 | 18 | 6 | 3 | 99/120 | 3 |
| earliest_deadline | 4 | 24 | 18 | 6 | 3 | 99/120 | 3 |
| highest_priority | 8 | 24 | 16 | 8 | 3 | 98/120 | 3 |
| highest_priority | 4 | 24 | 16 | 8 | 3 | 98/120 | 3 |
| earliest_completion | 8 | 24 | 17 | 7 | 3 | 99/120 | 3 |
| earliest_completion | 4 | 24 | 17 | 7 | 3 | 99/120 | 3 |

Across the matrix, 134 plans complete all tasks and 58 are partial; 785 task
slots complete and 175 remain incomplete. All incomplete records, including
24 zero-completion plans, remain in the denominator. Full-completion times
range from 14 to 74.75 s across these new rules. A partial prefix has null
completion time; its energy stops at prefix_end_s. The tables place complete
energy and partial prefix energy in separate fields. Neither lower energy on
an incomplete prefix nor its earlier stop establishes a better full mission.

The all-active serial-service necessary bound fails in three source scenarios,
under every rule/grid: map-1004-n8-p4 (service-only minimum 16 s),
map-1007-n2-p7 (14 s), and map-1007-n8-p7 (28 s). Vehicle v000 starts at source
SOC 0.16 with capacity 20 Wh and reserve 0.15: only about 0.2 Wh is usable.
Even ignoring every moving-power term and all travel, 180 W hover needs
0.8, 0.7 and 1.4 Wh over those respective lower bounds. These are exact-rational
checks of authored binary64 coefficients, not measured battery capacity.
The bound is specific to serial service with every vehicle airborne throughout
the prefix. Landing an unused vehicle or serving tasks simultaneously changes
the admitted class. Other partial plans are planner outcomes, not impossibility
certificates. No landing trajectory or post-prefix energy is claimed.

Refinement is not a monotone service improvement for this fixed selector.
In map-1003-n8-p3, task_id completes 7/8 tasks on the 8 m grid and 6/8 on 4 m.
The coarse plan cannot finish task t004 before its deadline at that decision,
so it serves t005, t006 and t007, ending at 59.5 s. The fine plan can serve
t004 with v006 at 56 s and selects it by task ID; it then serves t005 at 64 s,
leaving t006 expired and t007 late. More routing options change greedy choices.
Nested geometry therefore does not imply monotone completion for this fixed
rule. No global scheduling, path-length, completion-count or energy optimum is
claimed; the eight group rows are descriptive values on the same source cohort.

The independent audit checks 19,768 candidate rows, including unsupported
payload, expired, route, time and energy refusals. It certifies 22,046 path
edges and 151,166 Euclidean separation projections, with 762 closed-roadmap
cuts and 2,930 blocked endpoints. These are candidate/context counts, not
independent accidents or globally impossible missions. It independently obtains
21,684 minimal leg durations and integrates the velocity polynomial for their
energy. Those counts include rejected and unselected candidate paths; actual
accepted service is 785 intervals. All 960 terminal vehicle ledgers include
idle hover; 38 explicit waits and 58 partial stops are retained. The accepted
prior orientation/cut checker and canonical source are shared with the new
audit. Neither the task planner nor the prior roadmap producer is imported by
the audit process. This is executable checking, not a formal proof assistant.

The first development run exposed an over-cap analytic test input; the
[incident](task-service-development-incident.json) preserves the failure and
the admitted/refusal test correction before freezing. All 30 controls then pass
under both existing interpreters. Frozen code, source bindings and first full
outcomes remain unchanged. Three [supplemental controls](task-service-boundary-controls.json)
also check literal 1/16 Wh terminal equality and one binary64 step above/below
the allowed dwell. Frozen test 20 is a near-equality control; the separate fixture
supplies exact equality without editing the frozen test or adding source cases.
Four exact phase replays, complete CSV readback,
12 report-integrity refusals and five FND-01 metadata envelopes with 15 tamper
refusals are recorded by verification. Original 48 pilot and 480 main episodes
are recomputed separately under their original latency tapes; native results
and earlier failed exports are preserved.

These ideal C1 point references omit tracking error, wind, sensing/packet age,
actuator/body limits, communication and actual fault/landing dynamics. The known
localization-loss time only caps this reference. Continuous energy uses authored
power coefficients and is not native discrete-SOC parity or battery chemistry.
Next work should address task selection under changed route options, selective
airborne/landing states or simultaneous service in a separately declared model,
then explicit disturbances and closed-loop response. Storage Guard remains below
reserve; no source export, fresh installation, physical validation, operating
authority, remote publication or recovered-laptop integration is admitted.
