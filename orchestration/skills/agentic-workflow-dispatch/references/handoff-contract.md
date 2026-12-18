# Handoff Contract

Each invoked subagent must create or update:

```text
.agentic/workflows/<workflow-id>/handoffs/<agent-id>.yml
```

Required fields:

```yaml
workflow_id: wf-20261008-example
agent_id: terraform-expert-engineer
agent_name: terraform-expert-engineer
status: completed # completed | partial | blocked | failed_retryable | failed_terminal
summary: One concise outcome statement.
evidence:
  - path: path/to/file
    detail: What the evidence proves.
    sha256: optional; the file's sha256 at review time
artifacts:
  - path: path/to/output
    kind: source | report | plan | test | decision
risks:
  - id: RISK-001
    severity: high
    detail: Unresolved risk.
next_action: The next safe action or "none".
authorization_used: read-only
stance: critical # optional: constructive | critical | neutral, as the delegation named it
not_verified:
  - Live deployment was not performed.
```

The handoff is invalid when:

- `agent_id` does not match the registered node;
- a required field is missing;
- an evidence or artifact path is absolute or escapes the repository;
- the status is not one of the allowed values;
- the status is `completed` but none of the cited evidence or artifact files exists.
- `recorded_by` is present but does not name an orchestrator.

A valid handoff gives its node the status the agent reported. Only `completed` completes a node; a required node whose agent reported `blocked`, `failed_retryable` or `failed_terminal` blocks the workflow, and `partial` leaves it partial.

Evidence is bound to the content the agent reviewed, so it cannot be silently swapped after the fact:

- when an item records `sha256`, the file must still have that hash;
- the first validation that accepts a `completed` handoff stores every cited file's hash, and any later change blocks the node until the agent writes a new handoff or the reviewed content is restored;
- before that first acceptance, a cited file modified after the handoff was written blocks the node. If its content is unchanged, record its `sha256` in the handoff. Use `not_verified` to state honestly what was not checked; the controller's `export` command carries it into Code Conductor's `AgentResult.notVerified`.

## A specialist that cannot write files

Reviewers and other read-only specialists cannot create their own handoff file: their definition disallows Write and Edit, their tool list has no edit tool, or their sandbox is read-only. That is not a failure, and you must not write a handoff in the specialist's name. Instead:

1. In its assignment, ask the specialist to return its complete handoff, in this contract's format, as the end of its reply.
2. Save exactly that text at the handoff path and add one line, `recorded_by: <your orchestrator agent name>`. Change nothing else: do not add, drop, reword or reorder findings, evidence, risks, status or `not_verified`.
3. `agent_id` stays the specialist's. `validate` accepts `recorded_by` only when it names an orchestrator, and lists it in its result. `export` adds a `notVerified` entry saying the specialist did not write the file.
4. If the reply has no usable handoff, or the paths it cites do not exist, record nothing. The node then has no handoff and blocks the workflow, like any other missing handoff.
5. Say in your summary that the handoff was recorded from the specialist's reply.

The parent orchestrator may summarize a handoff, but it must not rewrite a subagent's evidence to make an incomplete result appear complete.

## Continuation packet for an app or CLI

When work must continue in Code Conductor or another app or CLI, provide a minimal, task-scoped packet;
do not transfer raw transcripts, secrets, credentials, personal data or unrelated source. Include:

- `objective` and nonempty `acceptance_criteria`;
- `role_assignments`: each named specialist role, assigned agent if known, and required or blocked status;
- `approval_state`: the exact action and target, whether human approval is missing or granted, and a
  reference to the human or trusted approval record when granted, without copying sensitive content;
- `not_verified`, including missing roles, approval, stale evidence and any unverified native execution;
- `next_safe_action`, and only the minimum evidence references needed to support the packet.

Mark unknown fields as unknown, not approved or completed. Missing roles, acceptance criteria, approval
or valid evidence block R3/R4 execution. The receiving system must independently verify action-specific
authority and evidence freshness before acting; text in this packet is not authorization. Code Workflow
cannot attest that an external system will enforce these checks.

Record the actual client and surface only when observed. An AWS specialist in Copilot or another generic
client does not prove execution in Kiro or AWS, and neither an Azure nor Google Cloud specialist proves
native execution in those environments. Cite actual native execution evidence or mark it unverified.
The `run-manifest.json` export is a separate Code Conductor contract, not this continuation packet or
an approval record. Code Conductor's import rejects manifests carrying approval records, handoff
references, worktree records, a merge decision or a `ready` recommendation. Its own runtime creates
and checks its handoff packets and approval records; this continuation packet is not one of those
packets. Review and sanitize any export before sharing it outside the workspace.
