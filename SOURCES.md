# Source register

Last updated: 2026-11-04

The ZIP snapshot owns research intent and acceptance. Files under [docs/provenance/](docs/provenance/)
are exact extracted bytes from `eng-research-specs-2026-10-28.zip`; the Notion
source was not independently retrieved. Mission, power, communication and noise
coefficients are authored synthetic T2 assumptions, with no empirical provenance.
No real flight data, imagery, private locations or human labels are ingested.
Private research and offline reproduction are authorized; no public code/data
redistribution license is assigned. Retain immutable lineage; corrections create
a new dataset/study version. No personal-data deletion lineage is applicable.

- [ORCA authors' project](https://gamma-web.iacs.umd.edu/ORCA/), inspected
  2026-11-04: reciprocal avoidance uses shared responsibility and a constrained
  velocity selection. Our simple reciprocal repulsion baseline is independently
  authored and is not ORCA; no source code, empirical timing or guarantee is reused.
- [PX4 multi-vehicle simulation](https://docs.px4.io/main/en/simulation/multi-vehicle-simulation),
  inspected 2026-11-04: candidate route for a future flight-stack extension.
  No PX4 dependency/integration was installed, run or qualified. This release's
  acceleration adapter is a lower-fidelity local model. A future PX4 study must
  pin an exact tested release and define its own workload/evidence gates.

Method references do not validate authored vehicle coefficients or prove flight
applicability. All research exchanges are versioned files; no sibling import is
required at runtime. AE-01/EN-02 cards and FND-02 providers are optional and are
not claimed as tested integrations here.


## Study inputs

The [original specification](docs/provenance/AE-04-drone-coordination.md) records the proposed scope. Use the [current research unit](docs/research/drone-coordination/README.md) to distinguish proposed questions from measured outcomes.

- [01-research-method.md](docs/provenance/01-research-method.md)
- [02-interface-contracts.md](docs/provenance/02-interface-contracts.md)
- [03-execution-plan.md](docs/provenance/03-execution-plan.md)

## Publication evidence

The [publication review](docs/results/2026/12-14/publication.json) records the source comparison and its limits. The [portable records](docs/results/2026/12-14/portable/README.md) are derivatives for review. Keep the original inputs for replay. See the [additional provenance review](docs/results/2026/12-14/additional-review.md).

## Frozen evidence

The [replay guide](docs/runbooks/frozen-replay.md) maps the original inputs to their current locations. Historical paths and hashes in receipts refer to the [published snapshot](https://github.com/alvarovillalbaa/drone-coordination/tree/bbe938b527020c2004768dd91122d61579a1edad).

The [v2 input map](successors/source-layout-v2/bindings.json) binds the current files to the published names. The [frozen inventory](successors/source-layout-v2/inputs.sha256) lists the expected bytes for each entry.
