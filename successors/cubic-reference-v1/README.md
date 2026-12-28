# AE04 cubic reference v1

An offline C1 reference through every position knot in the96exposed native
acceleration slots. It checks continuous speed and one-sided acceleration
peaks,then brackets the minimal uniform slowing of each fixed curve.
Read the [protocol](protocol.json) and [derivation and worked example](reference.md).

`study.py capture` and `audit.py capture` require external freeze/study pins.
Their `replay` modes also require stored result pins and never overwrite them.
Tests use source-free authored controls;the complete source matrix runs only
after a local freeze. No controller,mission-score transfer or flight claim.
Final findings and verification are linked through the owning README.
