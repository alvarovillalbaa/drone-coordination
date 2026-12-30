# AE-04 acceptance and completion audit

Last updated: 2026-11-04

This map covers the supplied AE-04 spec and common research method. A pass is a
computational development claim; physical and LLM evidence have separate limits.
The authoritative publication receipt and current status are in
[release-status.json](release-status.json). The thesis owns interpretation.

| Requirement | Implementation and authoritative evidence |
|---|---|
| R1: offline deterministic baselines and replay | `src/drone_coordination/allocation.py`, `simulation.py`; `scripts/replay.py`, unit/regression assertions and `docs/source-export-v3.json`. All assignments, state and metrics are recomputed from seeds, frozen code/inputs and original measured latency observations. Live host latency is not seedable; trace replay is not fresh timing replication. |
| R2: stale/frame/resource rejection; auditable acceptance | `contracts.py`, `tests/unit/test_workbench.py`; every accepted proposal has checks/version/time and every rejection has reasons in the run ledger. Local filter cannot be bypassed by a model; its explicit ablation retains proposal validation. |
| R3: three classical methods and one scoped learned candidate | Greedy, one-round central auction, sector-local decentralized assignment, learned linear bids. `experiments/training/` publishes eight candidate configurations per method, every score and frozen selected cards. Same cases, budget, observations and fault draws. |
| R4: 4/16/64/256 scaling; separate dynamics evidence | Every size is scheduled and measured, including stale/timeout failures. 2/8 fleets use a separate bounded-acceleration adapter. `experiments/main-v1/cases.json.gz`, results/analysis by fidelity. No PX4 or physical fleet capacity claim. |
| R5: denominators, uncertainty and all failures | `docs/model.md`, frozen protocol, complete slot ledger, `reports/main-v1/analysis.json`: whole-map intervals, censored makespans, undefined energy ratios, collisions, pair duration, deadline misses, aborts, bytes and timing. No drone/timestep pseudoreplication. |
| R6: valid negative or insufficient result | `reports/thesis.md`; hypotheses use preregistered thresholds and adjusted intervals. No requirement for AI superiority. |
| T1: mission/dynamics/contracts/fallback freeze | `docs/model.md`, `experiments/*/protocol.json`, `freeze.json`; civilian coverage/inspection only, constant altitude ENU, explicit multirotor hold/stop abstraction. |
| T2: simulator, metrics, classical baselines | Replaceable v1 JSON fixtures and Python APIs; built-in offline CLI; auditable planning/local-control layers and independent measurement. |
| T3: faults and dynamics-aware adapter checks | Delay/dropout/localization/wind/low-battery injections, bounded acceleration, braking, analytic cases, Decimal representative verification and three-step refinement. These verify equations and expose discrepancies; no independent flight observations are available. |
| T4: learned/generalization/ablations | Train/pilot/main seeds disjoint. Corridor map family, communication regimes and 64/256 sizes absent from training. Separate memory/filter/reciprocal/communication ablations; classical auction is model-choice comparator. Tools/retries fixed none/zero, so their ablations are inapplicable. No LLM experiment was selected; RQ3 remains untested. |
| T5: scaling, counterexamples, traces, thesis | Full proposal/outcome ledger; representative full-state trajectories; per-level tables, paired effects, risk/completion SVG and thesis. Source export recomputes all scheduled episodes. |
| Common G0/G1: scope, rights, executable baseline | Source spec, model reference, `docs/provenance/original-register.md`, FND-01 dataset manifest, synthetic-only source/version/split/rights declarations. No real flight logs or personal data. |
| Common G2/G3: pilot then protocol freeze | Pilot seeds 100..102, main 1000..1011; pilot variance and precision/budget rationale recorded before main execution; SHA-256 bindings include source/tests/scripts/environment/cases/cards/protocol. |
| Common G4/G5: complete runs, independent checks, reproducible release | Immutable receipt and ledgers; numerical verification; FND-01 linked bundle and tamper rejection; analysis replay; gitless second interpreter; private PR publication and exact-tree verification. Human scientific review explicitly deferred by user. |

The checked numerical boundary is representative independent energy/dynamics
accounting plus all-row failure/count/binding consistency. It does not constitute
an independently implemented flight simulator. Dynamics completion and collision
outcomes can change under timestep refinement; this evidence limits physical
inference and is retained. No fresh-install, hosted CI, real distributed-network,
LLM-provider, hardware, empirical calibration or G6 product/physical gate is
claimed. No additional portfolio spec is included.
