# Working in drone-coordination

Last updated: 2026-11-04

Implement AE-04 only. Read README.md, docs/provenance/AE-04-drone-coordination.md,
docs/model.md and experiments/*protocol.json before changing scientific code.
Runtime is offline and standard-library only. Never connect physical vehicles.
Preserve frozen protocols, code bindings, training cards and outcomes. A correction
after freezing creates a new study version; retain the old evidence.
All scenarios and vehicle properties are authored T2 synthetic inputs. Kinematic
scaling, low-order acceleration dynamics and physical validation are separate.

The supplied spec requires validation: run unit tests, scripts/verify.py, frozen
replay, analysis check, source-export replay and git diff --check. Record missing
proof honestly. Do not install dependencies under a failing Storage Guard.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
