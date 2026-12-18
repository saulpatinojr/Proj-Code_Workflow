# Changelog

## 0.1.0 (unreleased, pre-alpha)

Pre-alpha rebrand as **Code Workflow**, the slim, in-client sibling of Code Conductor. Previously distributed as the "claude-agentic-orchestrator" pack (v1 to v3.1).

### Added

- Repo-scope specialists `steward` and `babysit` (agent + skill each) in `repo-root/.claude/`, installed into the target repository's `.claude/agents` and `.claude/skills` when Claude Code is selected:
  - `steward` has three modes: `hygiene` (stale branches and issues, outdated dependencies and Actions, workflow permissions, missing ownership and docs, exposed secrets), `pack` (skill and agent frontmatter, cross-client contract, registry, placement, installer parity), and `release` (version bump, changelog, draft release notes). It fixes on a branch and opens draft pull requests only; it never tags, publishes, or merges.
  - `babysit` watches one pull request until CI is green or it is blocked: it diagnoses failing checks, re-runs a suspected flaky job once, fixes code rather than tests, handles review comments, and stops within 5 fix cycles or 60 minutes. It never merges, approves, force-pushes without asking, or says a change is ready to merge.

- `CLAUDE.md`: plain-language instructions for Claude in this repository (what it is, the lines it never crosses, how to check work, standing approval to push and open draft pull requests).
- Roles, stances and independence in the orchestration (Code Conductor ADR 0015): `agentic-workflow-dispatch` gains `references/roles-and-stances.md`, the Manager, Judge and Auditor rules shared with Code Conductor's `config/roles.yaml`. The orchestrator classifies the work (R0 to R4) and plans the nodes from the class, names a stance (`constructive`, `critical`, `neutral`) in every delegation, never lets a node review its own output, rules between disagreeing handoffs by requirements and policy, then executable evidence, then official references, with the agents' confidence last, and reads a pull request's checks and reviews from GitHub before the summary. R3 and R4 work stops before any external side effect and is sent to Code Conductor. Handoffs may record `stance`. The orchestrator still never says a change is ready to merge; the Claude Code template carries the section, and a test keeps every template and skill free of a readiness verdict.
- `workflow.py gates`: deterministic Terraform, Ansible, npm, and pytest checks, plus custom profiles in `tooling/gates.json`. Output is logged with a sha256. A missing tool is recorded as `skipped`, never as passed. `init --require-gates` makes gates mandatory.
- Evidence integrity in `validate`:
  - cited evidence and artifact paths must be repository-relative, and paths escaping the repository are rejected;
  - existing files are hashed;
  - a `completed` handoff must cite at least one real file.
- Completion is bound to what was reviewed and checked:
  - a handoff's cited files must keep the content they had when the handoff was accepted, or the sha256 the handoff records; a file modified after the handoff was written blocks its first acceptance;
  - gate results record a fingerprint of the repository's content outside `.agentic/`, and become stale, blocking validation and marked in the export, when that content changes;
  - a node takes the status its agent reported, so a handoff that reports `blocked` or a failure no longer completes the workflow.
- `workflow.py export`: writes `run-manifest.json` in Code Conductor's `RunManifest`/`AgentResult` shape, including `notVerified`. It never recommends `ready` and never writes a merge decision. Use `ccon import` on the Code Conductor side.
- `workflow.py doctor`: install health check covering clients, skills, hooks, registry freshness, and the `.agentic/.gitignore`.
- `init --risk R0..R4` and `--acceptance "a; b"`, both carried into the export.
- `--version`; workflow ids are validated to prevent path traversal.
- A stdlib `unittest` suite covering lifecycle, gates, evidence, export contract, hook redaction, the stop guard, doctor, product-boundary guards, and pack integrity. CI runs on Windows, macOS, and Linux.
- README, CHANGELOG, LICENSE, and an uninstall section in PLACEMENT.md.
- `orchestration/generate.py`: generates each client's orchestration in the user profile from templates. The first template is Claude Code: the orchestrator `agentic-orchestrator-anthropic-claude-code` (listing the specialists installed in Claude Code), six client-neutral workflow skills, a short rule, and hook configuration that is written but not turned on. The controller and hook are installed once in `~/.code-workflow/`. The generator is deterministic, records every file it writes with its sha256, never overwrites a file it did not write or that was changed since, and replaces the earlier installer's files only with `--replace-legacy`, after a backup. See `orchestration/README.md`.
- `discover --client` and `init --client`: an orchestrator counts only the agents its own client can run; the client is recorded in `WORKFLOW.json`.
- `orchestration/generate.py` now also generates GitHub Copilot's orchestration (`agentic-orchestrator-github-copilot` in `~/.copilot/agents`, for Copilot CLI, the GitHub Copilot app and VS Code, plus `~/.copilot/instructions/code-workflow.instructions.md`) and Codex's (`agentic-orchestrator-openai-codex.toml` in `~/.codex/agents`). Copilot gets the six workflow skills in `~/.copilot/skills`, and Codex in `~/.agents/skills`; both get hook files in the pack home that are written but not turned on. Because the GitHub Copilot app does not use `~/.agents/skills` in place, the generator also mirrors every pack skill APM put there into `~/.copilot/skills`, keeps the copies in step with APM, and adopts identical copies the app already made. `--client github-copilot` and `--client codex` select them.

- `orchestration/deploy.py`: one unattended run that installs or refreshes the agent packs with APM (it must be exactly the version Proj-Agent_Packs pins, 0.40.0), then runs the generator. `--dry-run` shows both steps and writes nothing; the first failure stops the run.
- `orchestration/generate.py --replace-mirror`: backs up, then replaces, Copilot skill copies that Code Workflow did not write (usually the app's own copies of an older APM version, which skipped the whole mirror), under `<pack home>/backup/<time>/`. A copy Code Workflow wrote and you edited is never replaced. Without the flag, the conflict report now says how to resolve it.
- `orchestration/generate.py --enable-hooks` (also on `deploy.py`) turns on Claude Code's hooks in the user settings and keeps them on in later runs; `--disable-hooks` removes them. The user-level hook acts only where `.agentic/` already exists, and `doctor` also looks for hooks in the user settings.
- Handoffs for specialists that cannot write files (read-only reviewers). The dispatch skill and handoff contract now say: the specialist returns its handoff in its reply, and the orchestrator saves it verbatim, adding only `recorded_by: <orchestrator>`. The controller accepts `recorded_by` only when it names an orchestrator, lists it in `validate`, and `export` adds a `notVerified` entry that the specialist did not write the file. Before this, a read-only reviewer's workflow always ended `blocked` with "handoff file is missing".
- `parse_handoff` reads block scalars (`key: >` folded, `key: |` literal, and the `-`/`+` forms), at the top level and inside list items. It turned them into empty lists and dropped their text, so a handoff whose `summary` or `next_action` was written that way was rejected as missing those fields. The dispatch skill also names the required handoff keys in the assignment, so a specialist that cannot read the contract still writes a valid handoff.

### Changed

- R3/R4 workflows remain blocked in the controller pending governed execution with named roles and human
  approval. App/CLI continuation now has a sanitized handoff contract, and exports no longer infer
  provider or harness identity from a specialist's handoff or an unrelated installed client. Exports
  preserve missing-authority, invalid-handoff and stale-evidence blockers instead of claiming completion;
  malformed handoff sections are reported as blockers rather than crashing export.
- APM 0.35.0 (latest stable) is the version for desktop setup instead of 0.33.0. `Proj-Agent_Packs/tooling/apm-version.txt` pins it since 2026-11-02 ([that repository's pull request #31](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/31)), so packs are validated and installed with 0.35.0. See `docs/setup-design.md`.
- `.gitignore` ignores `ml-data/`, a local folder for agent-run data that is never committed.
- The audit hook now records only allowlisted event fields: prompts, transcripts, assistant messages, and tool input/output are dropped. It creates `.agentic/.gitignore` so audit logs stay out of git.
- The handoff parser now reads the full contract (lists of mappings, `not_verified`) instead of line regexes, and status values are validated.
- The installers are rebranded and offer `doctor` at the end of the guided run.
- Agent discovery follows `CLAUDE_CONFIG_DIR`, `COPILOT_HOME` and `CODEX_HOME`, and treats every `agentic-orchestrator-*` agent, like the earlier `claude-agentic-orchestrator`, as an orchestrator rather than a specialist.
- Custom gates come from the repository's own `tooling/gates.json` first, so a controller installed once in the profile still runs each repository's checks.
- The Stop guard also finds the controller beside the hook's own pack home, and its message names the controller's real path.
- The two Claude-named skills are client-neutral in the generated orchestration: `subagent-delegation` and `workflow-hooks-and-guardrails`.

### Fixed

- The Codex and Copilot orchestrators now carry the handoff keys, the allowed `status` values and the `--agents` rule in their own instructions, as the Claude Code one already got by preloading the dispatch skill. A headless run on each had its specialist write `status: complete` and omit required keys, and Copilot started a workflow with the wrong agent because `init --mode one` without `--agents` takes the first available one. The three templates now say the same thing, and a test checks it.

- The README and setup design named APM 0.30.0 and 0.35.0; both now name 0.40.0, the version Proj-Agent_Packs and Code Conductor pin.

- Vendor facts re-verified on 2026-11-07 (issue #11): 40 of 40 now confirmed by `.github/scripts/check_vendor_facts.py`. Three only changed wording or page (GitHub Actions billing, VS Code prompt files, VS Code's `~/.copilot/agents`, now on the custom agent file reference). Antigravity withdrew the 2026-10-19 end date for workflows (deprecated, current ones keep working), so `docs/client-locations.md` and `docs/setup-design.md` say so. No GitHub page now states that the Copilot app reads `~/.copilot/agents`; that row is marked unverified and its fact removed.
- The registry reads agent descriptions that wrap over several lines in the file header, and trims long ones at a word boundary instead of mid-word.
- `install.ps1` writes `settings.json` without a byte-order mark. Both installers leave `settings.json` untouched when every hook entry is already present.
- Both installers keep the first `settings.json.backup-orchestrator`, so a re-run no longer replaces the backup of your original settings.
- A re-run no longer offers to overwrite the generated `tooling/agent-registry.yml`.
- `doctor` says when hooks or the AGENTS.md section are absent, instead of printing the "present" wording at INFO level.
- `doctor` looks for the controller and its hook beside the script that is running, not inside the repository being inspected. With the user-level install no repository holds copies, so it reported two false errors in every repository.

### Carried forward from 3.1 (re-verified against client docs 2026-10-08)

- Client adapters for Claude Code (`.md`), Codex (`.toml`), and Copilot (`.agent.md`), with shared SKILL.md skills.
- Multi-ecosystem agent discovery into one registry.
- Fail-open, opt-in stop guard; JSON output from Stop/SubagentStop for Codex's strict validation.
- Interactive Windows and macOS/Linux installers with client selection, VERIFY MODE, idempotent hook merge, and AGENTS.md section.
