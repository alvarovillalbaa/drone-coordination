# AE04 serial endpoint roadmap v1

Construct new offline C1 references for96retrospective source endpoint
requests on8/4m lattices. Keep endpoint impossibility,family-limited failure,
positive witnesses and horizon checks separate. Read the [protocol](protocol.json),
[derivation/examples](reference.md) and [exposed intake](intake.json).

Run source-free controls before freeze. `plan_study.py capture` and
`audit_plans.py capture` require external freeze/study pins. Their replay modes
also require stored result pins and never overwrite evidence. The audit uses
orientation geometry,cut closure and exact leg inequalities without importing
the planner. Findings/tables and preservation proof are linked through the
owning README after closure. No native mission or physical flight authority.
