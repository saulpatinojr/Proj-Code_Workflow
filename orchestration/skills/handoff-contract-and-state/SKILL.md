---
name: handoff-contract-and-state
description: Create, inspect, validate and resume durable workflow state and the structured handoffs specialists write.
---

Use this skill when work crosses agent boundaries, must be resumable, or needs evidence that a specialist actually finished its assignment.

Each workflow's state lives in `.agentic/workflows/<workflow-id>/` at the repository root. Treat `WORKFLOW.json` and the handoff files as authoritative, and conversation summaries as secondary. Use unique workflow IDs, stable agent IDs, explicit dependencies and idempotent artifact paths. `{{controller}} status --workflow <workflow-id>` prints the current state.

The allowed outcomes are `completed`, `partial`, `blocked`, `failed_retryable`, `failed_terminal` and `skipped_optional`. A required node without a valid handoff is never `completed`.

A specialist that cannot write files returns its handoff in its reply, and the orchestrator records it verbatim with `recorded_by`; the dispatch skill's handoff contract says how.

On resume, read the existing state, keep valid handoffs, retry only retryable nodes, and do not repeat completed work unless the user asks for a fresh run. Record conflicts instead of overwriting evidence.

For app or CLI continuation, use the dispatch skill's continuation packet. Missing roles, approval or
fresh evidence block R3/R4 execution; the packet itself grants no authority. Distinguish a generic client
invocation from observed native AWS/Kiro, Azure or Google Cloud execution, and report unknowns.

Read [references/state-model.md](references/state-model.md) before changing workflow state or deciding whether a run can resume.
