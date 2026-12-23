# Setup: design decisions and status

Agreed 2026-10-18 and updated as work lands; last updated 2026-11-02. `client-locations.md` holds the verified folder locations this plan depends on, and `agent-pack-prompt.md` defines what a pack is.

## Goal

Install agent packs once, into the user profile, so every repository can use them in the clients the user works in, on Windows and macOS:

- VS Code, with the Claude Code, Codex and GitHub Copilot agents, including VS Code's own agent interface;
- Kiro, the IDE;
- Google Antigravity, both the IDE and the app;
- the GitHub Copilot app.

Work order: VS Code first (Claude Code, Codex, Copilot), then Kiro and Antigravity in either order. The apps must work as well as the IDEs: the Antigravity app, the GitHub Copilot app, and VS Code's agent interface.

Code Workflow is the light sibling of Code Conductor; the same packs serve both and must eventually be approved, official APM packages.

## How success is measured

- **Current threshold:** scripts pull the selected agent packs from GitHub into the installed clients' folder locations, and the orchestration for those clients is generated locally.
- **100%:** APM pulls the selected agent packs, and a minimal engine, perhaps a workflow, generates the customized orchestration for the clients installed on that desktop.

## Decisions

| Topic | Decision |
|---|---|
| What a pack is | The canonical layout of `agent-pack-prompt.md` (version 2.3): `apm.yml` and `.apm/` with agents, skills, instructions and prompts, plus docs, tests, hook samples and tooling. APM generates every client's files at install time; there are no hand-built vendor targets, and build archives are never committed. One pack per role, with one primary agent and optional specialists. |
| Source of truth | The public GitHub repository `saulpatinojr/Proj-Agent_Packs`. Every change arrives as a pull request; merging it is the approval. Packs are installed from its company-owned mirror `hybridcloudworks/Proj-AgentPacks` (`apm install -g hybridcloudworks/Proj-AgentPacks` installs the whole catalog into the user profile for every client). |
| Orchestrators | Not packs. An orchestrator is a client's main coordinating agent. It is generated for each desktop from the tools found there and the packs, agents and skills the user selected, using a template per client. The Codex seed is kept unchanged in `Proj-Agent_Packs/orchestrators/` as reference. Orchestration templates are the current priority; the next section holds their decisions. |
| Clients and their folders | Each engine reads its own home folder, shared by all its surfaces: `~/.claude` (Claude Code CLI, its VS Code extension, VS Code's Claude harness), `~/.codex` with `~/.agents/skills` (Codex CLI, its VS Code extension, the ChatGPT desktop app), `~/.copilot` (Copilot in VS Code, Copilot CLI, the Copilot app), `~/.kiro` (Kiro IDE and CLI), and `~/.gemini/config` (Antigravity IDE, App and CLI). `client-locations.md` lists the verified paths per surface, re-verified 2026-10-18, and what still needs a hands-on test. |
| Platforms | Windows and macOS. Linux is not tested. |
| Distribution | Plain files in the user-profile locations, no plugins; the one exception is the small VS Code helper extension of orchestration decision 10. Until APM installs everything needed, a temporary script copies the needed files. The OneDrive folder `CodeFlow Agents` holds only the files the installed clients need and syncs them between laptop and desktop; it is never edited as a source. |
| Names and collisions | Packs and primary agents are named for the role. Names carry no artificial prefix; a qualifier inside a name, such as `build-python-mcp-server`, is fine. Two packs may ship the same name only with identical content, kept as one shared primitive in `Proj-Agent_Packs/shared-primitives/`; CI checks this. |
| Validation | Tier 1, deterministic: `Proj-Agent_Packs/tooling/validate_pack.py`, including an APM install for every target, on every pull request and weekly on Windows, macOS and Linux. Tier 2, AI: the generation engine creates or completes packs and checks them independently, as pull requests. Tier 3, keeping facts current: weekly watch workflows for vendor documentation (here), and for APM, draw.io and cloud icon releases (in Proj-Agent_Packs). Priority when choosing how: feasibility, then ease of use, then cost. |
| APM | 0.40.0, pinned in Proj-Agent_Packs CI (`tooling/apm-version.txt`) since 2026-12-08 (commit `09e59a9` there, after a full Linux, Windows and macOS validation run); 0.35.0 before that, from 2026-11-02 ([pull request #31 there](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/31)). Code Conductor pins the same version (its D-077). A weekly workflow reports newer releases. Desktop setup uses the pinned version. No APM version up to 0.35.0 installs packs into Antigravity at user scope: its `antigravity` target deploys nothing there (observed with 0.33.0 on 2026-11-01; the 0.34 and 0.35 release notes add nothing for it); not rechecked for 0.40.0. |
| Run records | Audit log and workflow records live in the user profile under the pack home, filed by repository. Nothing is written into the repository being worked on unless the user asks for committed evidence. |
| Pack home | One folder in the profile holds the controller, hook script, registry and state: `~/.code-workflow/` (approved). Hook commands reference it by absolute path. |
| Hooks | User-level only, and off until the user turns them on: `~/.claude/settings.json`, `~/.codex/hooks.json`, `~/.copilot/hooks/code-workflow.json`, `~/.kiro/hooks/` (documented for Kiro CLI V3; the IDE documents workspace hooks only), and `~/.gemini/config/hooks.json` for Antigravity. Codex requires the user to trust each hook once. The Copilot app documents no hooks. |
| Instructions | User-level only: `~/.claude/rules/code-workflow.md`, a marked section in `~/.codex/AGENTS.md`, `~/.copilot/instructions/code-workflow.instructions.md`, `~/.kiro/steering/`, and `~/.gemini/config/rules/` for Antigravity, where each file needs `trigger` frontmatter. The installer never creates `AGENTS.override.md`. The Copilot app keeps its own instructions inside the app. |
| Housekeeping | After every merge: stale branches deleted (automatic on merge in both repositories), temporary files and staging workspaces removed, and this file updated. |

## Orchestration decisions

Agreed 2026-10-18: the answers to the nine questions asked before step 5, and decision 10, which followed from the location check.

| # | Topic | Decision |
|---|---|---|
| 1 | Generator | Deterministic templates, filled from the clients detected on the desktop and the packs the user selected, so results are repeatable, free to run and testable. AI only helps write and review the templates. |
| 2 | Scope | One orchestrator per client, delegating only to agents installed in that client. Coordinating across clients is Code Conductor's job. |
| 3 | Selection | One selection file lists the chosen packs. It lives in the OneDrive folder, on Windows `C:\Users\<user>\OneDrive\Documents\CodeFlow Agents`, so laptop and desktop agree; the macOS path is set when the Mac is configured. Later the same list becomes APM's list of packages to install. |
| 4 | Where output goes | OneDrive holds the selection and the pulled packs. The orchestration is generated on each desktop, straight into each installed client's folders, and is never synced, because it depends on that desktop's tools. |
| 5 | Names | `<name>-<company>-<app>[-<version>]`, the version optional. Examples: `agentic-orchestrator-anthropic-claude-code`, `agentic-orchestrator-openai-codex`, `agentic-orchestrator-github-copilot`. The client part keeps orchestrators apart where clients read each other's folders. |
| 6 | Missing agents | Setup, and later APM, installs or updates the packs the selection lists, so the agents an orchestrator needs are present. When an orchestrator still lacks an agent, or its client cannot delegate, it works through rules, skills and step-by-step workflows instead and tells the user which pack to install, for example from a post-install hook. |
| 7 | Hooks | Generated where a client supports them, and off until the user turns them on. |
| 8 | Order | VS Code first: Claude Code, Codex and Copilot. Then Kiro and Antigravity, in either order. The apps (Antigravity app, GitHub Copilot app, VS Code's agent interface) must work too. |
| 9 | Home | Templates and the generator live in Code Workflow, the tool that runs on the desktop. Packs stay in Proj-Agent_Packs. |
| 10 | Settings an orchestrator needs | Setup never changes a client setting silently. In VS Code, a small helper extension from Code Workflow, installed from a local file and never published, checks the settings the installed orchestrators need. When one is off it shows a notification with **Turn On** (changes the user setting after the click), **Open Setting** (opens Settings filtered to that setting) and **Don't Ask Again**. The first check is `github.copilot.chat.cli.customAgents.enabled`, which the Copilot orchestrator needed in VS Code's Copilot harness. Agreed 2026-10-18. On 2026-12-23 that setting was gone from VS Code's settings reference, so this first check may no longer be needed. |

### What the location check means for the templates

- **One orchestrator per engine.** Surfaces that share an engine share its folder, so `agentic-orchestrator-github-copilot` serves Copilot in VS Code, Copilot CLI and the Copilot app, and the Antigravity one serves its IDE, App and CLI.
- **Workflow steps are skills.** A skill is the one form every client runs as a slash command. Antigravity's workflows are deprecated (current ones keep working for now), Codex custom prompts are deprecated, and VS Code prompt files run only in the harness being retired.
- **Skills go to each client.** `~/.agents/skills` reaches only Codex and Copilot; Claude Code, Kiro and Antigravity each need their own copy.
- **Antigravity IDE has no documented custom agents yet.** Its App and CLI read `~/.gemini/config/agents/`; until the IDE does, the IDE gets the rules-and-skills fallback of decision 6.
- **VS Code's Copilot harness**, now becoming the default, reads `~/.copilot/agents`. It used to need `github.copilot.chat.cli.customAgents.enabled`; VS Code's settings reference no longer lists that setting (checked 2026-12-23).
- **Kiro:** target the CLI V3 formats, which become the default with CLI 3.0 at the end of October 2026.

## What exists today

- **Packs:** 20 in `Proj-Agent_Packs`, all passing validation with an APM install for six targets. Five were generated from third-party skill collections (Notion, CloudFlare, Docker, Google Cloud, FinOps); 13 had their missing examples, templates and prompts filled; two were restructured. The Cloud Cybersecurity collection is parked (issue #22).
- **Shared primitives:** the draw.io skills shared by the AWS, Azure and Google Cloud packs, and the evaluation agent, four skills, security instruction and two prompts shared by the Python and TypeScript packs.
- **Code Workflow 0.1.0, pre-alpha:** controller, hooks, and an orchestrator agent for Claude Code, Codex and Copilot, installed per repository by the old installers. `orchestration/generate.py` now writes Claude Code's orchestration into the user profile, with the controller installed once in `~/.code-workflow/`. The local setup script that also pulls the packs is not built yet.
- **Engine:** `Proj-Agent_Packs/tooling/generate_pack.py` generates and gap-fills packs headlessly and publishes them as pull requests.

## Plan

| # | Step | Status |
|---|---|---|
| 1 | Pack validator, tier 1 | Done, in Proj-Agent_Packs |
| 2 | Generation engine and the remaining packs | Done |
| 3 | Bind workflow completion to the reviewed content and the gates' results | Done, pull request #1; moving state into the pack home remains |
| 4 | Remove the remaining prompt-name collisions with qualified names | Done, Proj-Agent_Packs pull request #23; CI now fails on any install collision |
| 5 | **Orchestration templates, one per client:** how the orchestrator, handoffs, workflows, hooks, agents and skills are expressed in each client's own files, and a template that generates them from the selected packs | In progress: the generator and the Claude Code template are built and verified end to end in the real client; the GitHub Copilot and Codex templates are built (2026-10-30); the VS Code helper extension, then Kiro and Antigravity, next |
| 6 | Local setup: a script pulls the selected packs into the client locations and runs the generator (current success threshold). It checks every installed file against the hash APM's lock file records for it, ignoring line endings (APM writes Claude command files with Windows line endings); an exit code of 0 is not enough (progress log, 2026-11-02) | After step 5 |
| 7 | APM pulls the packs and a minimal engine generates the orchestration (100%) | After step 6 |
| 8 | Verify Kiro and Antigravity, and the Copilot app, in the real clients | With steps 5 and 6; all of them are installed on the reference machine |
| 9 | Decide on the `CLAUDE_CODE_OAUTH_TOKEN` secret for generation on GitHub | Open, issue #21 in Proj-Agent_Packs |

## Progress log

- 2026-10-18: `Proj-Agent_Packs` created; the Python Distinguished Engineer pack restructured to prompt v2.1 and validated with an APM install for six targets.
- 2026-10-18: shared tooling in Proj-Agent_Packs; 15 packs converted to prompt v2.3. Six source folders were third-party skill collections that needed generation, not conversion.
- 2026-10-18: generation engine; Notion, CloudFlare, Docker, Google Cloud and FinOps generated, and 13 packs gap-filled, all as pull requests and merged.
- 2026-10-18: shared primitives for cloud diagrams and for Python and TypeScript; the Codex orchestrator moved out of the packs; client list extended to Antigravity, Kiro and the Copilot app, with their locations verified where documented.
- 2026-10-18: Code Workflow binds completion to reviewed evidence and fresh gates (pull request #1); prompt-name collisions removed in Proj-Agent_Packs (pull request #23).
- 2026-10-18: orchestration decisions agreed; every client's current locations re-verified against official documentation.
- 2026-10-18: orchestration generator and the Claude Code template. Generated into the real profile, replacing the old installer's files after a backup, then a one-agent workflow ran end to end in Claude Code: delegation, handoff, gates, `validate` completed.
- 2026-10-19: the orchestration roles move here from Code Conductor's agent files (Code Conductor ADR 0015): stances, risk class to nodes, no self-review, the arbiter's order of authority and the GitHub check are in the dispatch skill's `roles-and-stances.md` and the Claude Code template. Code Conductor ships no agent files any more; both products take their specialists from Proj-Agent_Packs, and both pin APM 0.33.0.
- 2026-10-30: APM 0.35.0 chosen for its bug fixes, to be pinned in Proj-Agent_Packs; desktop setup installs the pinned version. Code Conductor's pin is updated separately, in its own repository. Correction 2026-11-01: the Proj-Agent_Packs pin change never landed; `tooling/apm-version.txt` still says 0.33.0 and issue #29 there is open. Resolved 2026-11-02: [Proj-Agent_Packs pull request #31](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/31) pins 0.35.0 and closed the issue.
- 2026-11-01: the draw.io diagram packs (AWS and Azure designers; AWS, Azure and Google Cloud architects) were reviewed through Code Workflow workflows: three live generation tests in Claude Code and two independent reviews. The shared skills' facts held, but the packs' own content contradicted draw.io's current libraries and the checker passed icons that draw incompletely. The fixes are one Proj-Agent_Packs pull request (AWS and Azure packs 1.5.0, Google Cloud 1.3.0), independently reviewed. On the reference machine the installed packs matched their releases in Claude Code, Codex, Copilot and Kiro; the orchestration generator refreshed the Claude Code roster (39 specialists) and added the Codex and Copilot orchestrators. Still open: Antigravity has no packs (APM cannot install them there), and VS Code's Copilot harness needs `github.copilot.chat.cli.customAgents.enabled`, which is off. Agent-run data for evaluation is kept locally in `ml-data/`, which is git-ignored.
- 2026-11-02: the draw.io pack fixes were released, and the reference machine runs APM 0.35.0.
  - Released: [Proj-Agent_Packs pull request #30](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/30) merged; AWS and Azure packs 1.5.0, Google Cloud 1.3.0. APM 0.35.0 is pinned there ([pull request #31](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/31)).
  - Installing took three runs of `apm install -g`. The lock file (`~/.apm/apm.lock.yaml`, APM's record of what it installed) still listed the packs under the mirror's earlier name, `hybridcloudworks/AgentPacks`. The first run therefore skipped every file the new releases changed, then deleted the old copies: 183 files missing, exit code 0. The second run restored all but one skill, which it mistook for a skill the user wrote. The third run restored that one.
  - Verified afterwards:
    - All 2,764 paths the lock records are present.
    - The 2,056 files it records hashes for match, except 184 Claude command files that differ only in line endings, as with 0.33.0.
    - The five released packs' skills are identical to their source in Claude Code, Codex and Kiro.
  - Two release-pipeline faults surfaced in Proj-Agent_Packs:
    - GitHub starts no workflow when more than three tags are pushed at once. Release tags must be pushed one per command.
    - The publish workflow copied two release tags to the mirror as *lightweight* tags (bare pointers to a commit, unlike the annotated originals). Publish runs then failed, although the mirror's `main` still updated. The cause was `actions/checkout` before v6.0.2. [Pull request #32](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/32) adds a fetch of the real tags, and [pull request #33](https://github.com/saulpatinojr/Proj-Agent_Packs/pull/33) moves every workflow to checkout v7.0.1; both are merged. With the owner's approval, the two mirror tags were replaced once; all 25 tags match, and publishing passes again.
  - Code Conductor still pins APM 0.33.0. Its decision D-077 keeps both repositories on the same version, so it needs a pull request there.
  - `ml-data/` was removed; the ignore rule stays.
- 2026-12-09: pins realigned across the three repositories.
  - Proj-Agent_Packs pins APM 0.40.0 (since 2026-12-08). Code Conductor had stayed on 0.33.0, so its pack catalog refused every current Agent Packs release; its pull request #204 moves it to 0.40.0 and the `typescript-distinguished-engineer` pack to 1.6.0.
  - Six release tags named by Proj-Agent_Packs' root `apm.yml` did not exist in either repository (`aws-cloud-architect-v1.8.1`, `aws-expert-designer-v1.8.1`, `azure-cloud-architect-v1.8.1`, `azure-expert-designer-v1.8.1`, `google-cloud-architect-v1.7.1`, `google-cloud-expert-designer-v1.0.0`), so `apm install` and `apm update` of the whole catalog failed. All six pass `validate_pack.py --install-check` with APM 0.40.0; the tags still need pushing.

## Decisions still needed

- Whether regeneration of a failing pack may replace the source automatically, or always waits for approval of the diff (current design: waits, through a pull request).
