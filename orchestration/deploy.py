#!/usr/bin/env python3
"""Deploy Code Workflow on this computer in one unattended run: the agent packs, then the orchestration.

  python orchestration/deploy.py              install or refresh the packs with APM, then generate
  python orchestration/deploy.py --dry-run    show what APM and the generator would change; write nothing

Steps, in order; the first failure stops the run with a non-zero exit:
  1. APM must be on PATH and be exactly APM_VERSION, the version Proj-Agent_Packs pins.
  2. apm install -g <catalog> --target <detected clients>,agent-skills, then apm update -g --yes.
  3. orchestration/generate.py: each detected client's orchestrator, and the Copilot pack-skills mirror.

No client permission is changed. Copilot asks before it runs the controller in the pack home, which is outside
the repository; approve it in the session, or start Copilot CLI with --add-dir <pack home>.

Nothing here prompts. Standard library only, Python 3.8 or later.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling modules, also under python -I
import generate  # noqa: E402

APM_VERSION = "0.40.0"  # keep equal to Proj-Agent_Packs/tooling/apm-version.txt
CATALOG = "hybridcloudworks/Proj-AgentPacks"
# Client id -> APM target. agent-skills is always added: Codex reads it, and it is the Copilot mirror's source.
APM_TARGETS = {"claude-code": "claude", "codex": "codex", "github-copilot": "copilot"}


def command(tool: str, override: str | None) -> list | None:
    """The command line for a tool: an explicit path (a .py file runs with this interpreter), or PATH lookup."""
    if override:
        return [sys.executable, override] if override.endswith(".py") else [override]
    found = shutil.which(tool)
    return [found] if found else None


def run(step: str, argv: list) -> bool:
    print(f"\n==> {step}\n    {' '.join(argv)}", flush=True)
    return subprocess.run(argv, stdin=subprocess.DEVNULL).returncode == 0


def apm_version(apm: list) -> str | None:
    result = subprocess.run(apm + ["--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    match = re.search(r"(\d+\.\d+\.\d+)", result.stdout + result.stderr)
    return match.group(1) if match else None


def detected_clients() -> list:
    return [client for client in sorted(generate.CLIENTS) if generate.client_home(client).is_dir()]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="show what would change and write nothing")
    parser.add_argument("--replace-legacy", action="store_true", help="passed to generate.py")
    hooks = parser.add_mutually_exclusive_group()
    hooks.add_argument("--enable-hooks", action="store_true", help="passed to generate.py")
    hooks.add_argument("--disable-hooks", action="store_true", help="passed to generate.py")
    parser.add_argument("--apm", help=argparse.SUPPRESS)  # test hook: path to the apm executable
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    apm = command("apm", args.apm)
    if not apm:
        print(f"APM is not on PATH. Install APM {APM_VERSION} (winget install --id Microsoft.APM --version "
              f"{APM_VERSION}), then run this again.")
        return 1
    version = apm_version(apm)
    if version != APM_VERSION:
        print(f"APM {version or 'of unknown version'} found; this deployment needs exactly {APM_VERSION}. "
              "Nothing was changed.")
        return 1
    clients = detected_clients()
    if not clients:
        print("No supported client found (Claude Code, Codex or GitHub Copilot). Nothing was changed.")
        return 1
    targets = ",".join([APM_TARGETS[c] for c in clients] + ["agent-skills"])
    dry = ["--dry-run"] if args.dry_run else []
    if not run("Installing the agent packs", apm + ["install", "-g", CATALOG, "--target", targets] + dry):
        return 1
    if not run("Refreshing the agent packs", apm + ["update", "-g", "--yes", "--target", targets] + dry):
        return 1
    generator = [sys.executable, str(Path(generate.__file__).resolve())] + dry + \
        (["--replace-legacy"] if args.replace_legacy else []) + \
        (["--enable-hooks"] if args.enable_hooks else []) + (["--disable-hooks"] if args.disable_hooks else [])
    if not run("Generating the orchestration", generator):
        return 1
    print("\nDeployment finished." if not args.dry_run else "\nDry run finished: nothing was written.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
