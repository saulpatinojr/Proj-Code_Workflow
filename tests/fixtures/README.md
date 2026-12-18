# Test fixtures

`code-conductor-contracts.schema.json` is a snapshot of
[`packages/schemas/schema/contracts.schema.json`](https://github.com/saulpatinojr/Proj-Code_Conductor/blob/main/packages/schemas/schema/contracts.schema.json)
from the sibling Code Conductor repository (Apache-2.0, same owner).
It was refreshed from commit `43fb4919b90f7a8c3a7d687f2f8366bd11ef4cc5`.

`workflow.py export` must produce documents that validate against it. That is the
shared contract (Code Conductor ADR 0011). Refresh this snapshot whenever Code
Conductor changes the schema, then rerun the test suite. The stdlib test validator
checks only the subset it implements; it is not a substitute for an import through
Code Conductor's own schema validator and runtime.
