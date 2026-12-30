# Civilian mapping coverage

## Questions and order

1. Which civilian survey cases complete under the baseline?
2. How do delays and missing observations change coverage?

## Hypotheses

Working interpretation of the [study scope](../../../docs/provenance/AE-04-drone-coordination.md). A nominal completion count may conceal gaps in actual survey coverage.

## Reasoning

Mapping success depends on which observations arrive as well as how many tasks finish.

## Method

Review the existing offline benchmark traces against their declared coverage and failure criteria. Keep failed cases in the denominator. Use the [recorded method or acceptance criteria](../../../docs/model.md). This outline leaves the original protocols and thresholds unchanged.

## Evidence and status

See the [study record](../../../README.md) and [supporting references](../../../REFERENCES.md) for existing results. Simulation evidence cannot establish operational readiness. The next review should check the first question against the recorded assumptions before extending the comparison.

## Reproducibility

[Source layout v2](../../../successors/source-layout-v2/README.md) tests whether the publication can be recovered from this checkout. See the [replay procedure](../../runbooks/frozen-replay.md) before running historical commands.
