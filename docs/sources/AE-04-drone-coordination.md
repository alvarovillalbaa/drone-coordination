# AE-04 — Scalable autonomous coordination of civilian drone fleets

**Proposed repository:** `drone-coordination`  
**Status:** Proposed simulation research, 2026-10-28; no operational swarm deployment.  
**Intent source:** [eng-research, Aerospace → Autonomous drone coordination](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae), asking how large multi-drone suites can navigate and coordinate using AI.

## 1. Research goal and useful standalone system

Develop a reproducible multi-vehicle coordination benchmark and planner interface for civilian mapping, infrastructure inspection, and post-disaster area survey. Separate three problems: task allocation, route/trajectory planning, and local collision avoidance. A useful result identifies which layer benefits from learning or a decision model, at what fleet size, and under which communication and uncertainty conditions.

The standalone product is a simulator-facing coordination workbench with classical baselines, failure scenarios, trace replay, and evaluation reports. It must run with a small offline fixture and deterministic policies before any external model is connected. A user can substitute their own vehicle model or task set through versioned adapters. Potential customers include robotics researchers and civilian fleet developers; willingness to pay is unverified.

**RQ1:** When does decentralized coordination outperform a central planner once communication delay, bandwidth, and compute are included? **RQ2:** Does learned task allocation improve completed coverage per energy budget compared with well-tuned classical assignment? **RQ3:** Can a high-level language-model planner add useful re-planning capability while preserving deterministic execution constraints?

H1 predicts that decentralized planning reduces latency growth at large fleet sizes but may reduce global efficiency. H2 predicts that a learned allocator generalizes poorly without explicit tests on new maps and fleet sizes. H3 predicts that a constrained model-assisted planner is competitive only for a subset of low-frequency planning tasks. These are research hypotheses, not promises of AI superiority.

## 2. Scope and architecture

The first phase uses point-mass or simple kinematic vehicles to study algorithmic scaling; the second uses dynamics-aware software-in-the-loop for a smaller fleet. Never present thousands of kinematic agents as proof of thousands of flight-capable aircraft. [PX4's multi-vehicle simulation documentation](https://docs.px4.io/main/en/simulation/multi-vehicle-simulation) provides candidate integration routes [AER-S07]; implementation must pin a tested version rather than depend on the moving `main` documentation.

Use a planning hierarchy: mission allocator → trajectory planner → local constraint filter → simulated vehicle controller. The local controller owns short-horizon dynamics and the ability to reject stale or infeasible setpoints. Model-generated plans are typed proposals passed through geometry, timing, energy, and state-validity checks. FND-02 may execute these proposals, but model output cannot disable the constraint filter.

Proposed fleet sizes are 4, 16, 64, and 256 in the lightweight simulator, with a 2–8 vehicle dynamics-aware study as resources permit. These are workload assumptions, not demonstrated capacity. Missions are nonadversarial area coverage and inspection with geometric obstacles, declared geofences, and resource constraints. Exclude pursuit, interception, weapon carriage, and autonomous physical deployment.

## 3. Contracts and failure semantics

| Contract | Fields and invariants |
|---|---|
| Vehicle state | Stable ID, monotonic timestamp in s, position in m, velocity in m/s, explicit ENU/NED/local frame, covariance, state-of-charge fraction, current mode |
| Task | Geometry/reference frame, validity interval, priority definition, required sensing payload, completion criterion, energy/communication constraints |
| Plan proposal | Assignment version, observation cutoff time, trajectories and expiry, expected resource use, assumptions, model/provider/harness identifiers when applicable |
| Execution event | Proposal/accept/reject/fallback status, reason, constraint checks, applied setpoint, measured simulated outcome |
| Result | Mission-level coverage, completed tasks, separation violations, collisions, energy, latency, communication bytes, deadline misses and aborted missions |

Reject unknown frames, stale observations, duplicated vehicle IDs, nonfinite values, and plans that refer to unavailable capabilities. A late plan cannot be replayed against a newer world state without revalidation. Define low-battery, communication-loss, and localization-uncertainty fallbacks in scenario configuration. Holding position may be invalid for fixed-wing aircraft; fallback semantics must match vehicle class.

Every run records the full model–prompt–tool–memory–retry configuration. Timeouts, parsing failures, and fallback actions count as outcomes. Network outages cannot be excluded simply because they hurt one method's score.

## 4. Comparators and experimental design

Implement greedy assignment, a centralized optimization or auction-based allocator, and a decentralized rule-based allocator. Use a dynamics-aware local planner plus a reciprocal avoidance baseline where its assumptions fit. [The ORCA authors' project page](https://gamma-web.iacs.umd.edu/ORCA/) documents a classical reciprocal collision-avoidance method [AER-S08]; its stated assumptions must not be interpreted as an unconditional guarantee for delayed, uncertain aircraft dynamics.

Compare learned or model-assisted allocation only after the classical baselines are tuned on the same training scenarios. Use a factorial matrix of fleet size, map density, task arrivals, payload heterogeneity, communication delay/dropout, localization error, and wind/model discrepancy. Publish the compute and communication budgets. Equal wall-clock opportunities and equal information availability matter more than equal model call count.

Split by map family and task-generation seed, with a held-out fleet size and a held-out communication regime. Keep curriculum, reward tuning, prompts, and few-shot examples out of the final test set. Evaluate on shared scenario seeds for paired estimates and use independent episodes as the statistical unit, not each timestep or drone as an independent replicate.

Primary endpoints are completion under declared constraints, energy per completed task, mission makespan, worst-case planning latency, and safety-constraint violations. Report collision counts, minimum separation distributions, violated time duration, and aborted episodes separately. An average reward can conceal dangerous outliers and is never the sole endpoint. Ablate memory, model choice, tool access, retry policy, constraint filtering, and communication assumptions one at a time.

## 5. Statistical interpretation and evidence limits

Preregister episode counts from a precision or detectable-effect calculation after a pilot. For an all-success binary test with zero failures, a one-sided 95% binomial upper bound is approximately 3/n for independent episodes; this is a statistical approximation, not a flight-safety certification argument. Correlated episodes, shared maps, or nonrepresentative scenarios weaken that interpretation. Report exact intervals where practical and do not infer rare-event operational safety from a small simulation suite.

Use bootstrap intervals clustered by independent map/episode family where dependence requires it. Report performance curves across fleet sizes and latency percentiles with the host specification. Record failed runs, scheduling overload, and unobserved completion. A method that abstains more often may reduce collisions by doing less work; plot risk against completion and coverage.

Synthetic scenarios are appropriate for algorithm comparison, but physical applicability needs model validation. A later study can replay consented civilian flight logs after verifying rights, synchronization, and anonymization requirements for any imagery or location-sensitive data. No real fleet data is assumed available now.

## 6. Acceptance criteria

- **AE-04-R1:** Deterministic baselines run offline and reproduce assignments and aggregate metrics from the same seed and frozen dependencies.
- **AE-04-R2:** Contract tests reject stale plans, frame mismatches, and invalid resource assumptions. Every accepted plan has an auditable validation event.
- **AE-04-R3:** At least three classical methods and one clearly scoped learned/model-assisted candidate receive matched evaluation. If a candidate cannot run within the budget, report that result rather than silently changing the budget.
- **AE-04-R4:** All proposed fleet-size levels are measured or explicitly marked resource-limited; report lightweight and dynamics-aware evidence separately.
- **AE-04-R5:** Every primary metric has a defined denominator, uncertainty estimate, and failure treatment. Zero observed collisions is described only for the tested conditions.
- **AE-04-R6:** The study can conclude that a classical allocator is preferable, AI adds no benefit, or evidence is insufficient. Release quality depends on reproducibility and valid inference, not beating a baseline.

## 7. Reuse, repository plan, and milestones

Require FND-01 `research-contracts`; use FND-02 `decision-runtime` only for model-assisted experiments. Optional AE-01 `sensing-aircraft` vehicle/mission cards and EN-02 `storage-density` energy envelopes provide realistic inputs. AE-06 `coupled-flight-validation` consumes selected fleet scenarios and returns evidence about model validity. Publish decision traces to AI-01 `evaluation-lab`, failure data to AI-03 `data-feedback`, and bounded oversight cases to AI-04 `objectives-oversight`. AI-05 `context-memory` can supply an optional mission-memory policy; all exchanges remain versioned and replaceable.

Proposed structure: `src/allocation/`, `src/planning/`, `src/constraints/`, `adapters/simulators/`, `scenarios/`, `baselines/`, `experiments/`, `replay/`, `evaluation/`, and `thesis/`.

1. **AE-04-T1:** Freeze mission classes, vehicle dynamics levels, contract semantics, and fallback behavior.
2. **AE-04-T2:** Implement the lightweight simulator adapter, deterministic baselines, and auditable metrics.
3. **AE-04-T3:** Add fault injection and dynamics-aware adapter validation on a small fleet.
4. **AE-04-T4:** Add the bounded AI candidate and execute preregistered generalization and ablation experiments.
5. **AE-04-T5:** Publish scaling results, counterexamples, trace bundles, and a reproducible thesis.

Moving beyond simulation requires a separately defined civilian operating concept, responsible operator, applicable local permissions, tested vehicle limits, and controlled field-test plan. This package does not authorize or initiate that transition.
