# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/drone-coordination" && cd "$work/drone-coordination"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/drone-coordination/tree/bbe938b527020c2004768dd91122d61579a1edad) with tree `494141222c245f622101e6d0e1eb9e0d615e5d13`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [AGENTS.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/AGENTS.md) | [successors/source-layout-v2/originals/AGENTS.md.snapshot](../../successors/source-layout-v2/originals/AGENTS.md.snapshot) |
| [docs/acceptance.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/acceptance.md) | [successors/source-layout-v2/originals/docs/acceptance.md.snapshot](../../successors/source-layout-v2/originals/docs/acceptance.md.snapshot) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) |
| [docs/sources/AE-04-drone-coordination.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/AE-04-drone-coordination.md) | [docs/provenance/AE-04-drone-coordination.md](../../docs/provenance/AE-04-drone-coordination.md) |
| [docs/sources/README.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/README.md) | [docs/provenance/original-register.md](../../docs/provenance/original-register.md) |
