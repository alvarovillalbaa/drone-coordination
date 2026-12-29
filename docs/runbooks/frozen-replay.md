# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/drone-coordination/tree/bbe938b527020c2004768dd91122d61579a1edad) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 7 files below byte-identical at their registered paths. For example, [this study record](../../successors/task-cardinality-v1/source-binding.json) pins [docs/sources/README.md](../../docs/sources/README.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [AGENTS.md](../../AGENTS.md)
- [docs/acceptance.md](../../docs/acceptance.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md)
- [docs/sources/AE-04-drone-coordination.md](../../docs/sources/AE-04-drone-coordination.md)
- [docs/sources/README.md](../../docs/sources/README.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/drone-coordination/archive/bbe938b527020c2004768dd91122d61579a1edad.tar.gz).

~~~sh
set -eo pipefail
revision=bbe938b527020c2004768dd91122d61579a1edad
test "$(git rev-parse "$revision^{tree}")" = "494141222c245f622101e6d0e1eb9e0d615e5d13"
stage=$(mktemp -d)
git archive --format=tar --prefix=drone-coordination/ "$revision" | tar -xf - -C "$stage"
cd "$stage/drone-coordination"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 371 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/03-execution-plan.md) | [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/AE-04-drone-coordination.md](https://github.com/alvarovillalbaa/drone-coordination/blob/bbe938b527020c2004768dd91122d61579a1edad/docs/sources/AE-04-drone-coordination.md) | [docs/sources/AE-04-drone-coordination.md](../../docs/sources/AE-04-drone-coordination.md) | 8ad0a33942c3418246d14860c1a9d754ef726f4f101843a69a542cfecefac094 |
