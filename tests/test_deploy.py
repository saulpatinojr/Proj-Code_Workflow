"""Unattended deployment: APM version gate, pack install and refresh, then generation."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from test_orchestration import COPILOT_ORCHESTRATOR, ORCHESTRATOR, Profile

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "orchestration" / "deploy.py"
sys.path.insert(0, str(ROOT / "orchestration"))
import deploy  # noqa: E402

FAKE_TOOL = '''import json, os, sys
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[1:] == ["--version"]:
    print("Agent Package Manager (APM) CLI version " + os.environ.get("FAKE_APM_VERSION", "0.0.0"))
sys.exit(1 if sys.argv[1:2] == [os.environ.get("FAKE_FAIL", "")] else 0)
'''


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.p = Profile()
        self.p.add_copilot()
        self.log = self.p.base / "calls.jsonl"
        self.apm = self.p.write(self.p.base / "fake_apm.py", FAKE_TOOL)
        self.p.extra_env = {"FAKE_LOG": str(self.log), "FAKE_APM_VERSION": deploy.APM_VERSION}

    def tearDown(self):
        self.p.cleanup()

    def deploy(self, *args):
        return subprocess.run([sys.executable, str(DEPLOY), "--apm", str(self.apm), *args], env=self.p.env(),
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)

    def calls(self) -> list:
        if not self.log.is_file():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def test_installs_refreshes_then_generates_for_detected_clients(self):
        result = self.deploy()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        targets = "claude,copilot,agent-skills"
        self.assertEqual(self.calls(), [
            ["--version"],
            ["install", "-g", deploy.CATALOG, "--target", targets],
            ["update", "-g", "--yes", "--target", targets],
        ])
        self.assertTrue((self.p.claude / "agents" / f"{ORCHESTRATOR}.md").is_file())
        self.assertTrue((self.p.copilot / "agents" / f"{COPILOT_ORCHESTRATOR}.agent.md").is_file())
        self.assertIn("Deployment finished.", result.stdout)

    def test_wrong_apm_version_stops_before_any_change(self):
        self.p.extra_env["FAKE_APM_VERSION"] = "0.33.0"
        before = self.p.snapshot()
        result = self.deploy()
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"needs exactly {deploy.APM_VERSION}", result.stdout)
        self.assertEqual(self.calls(), [["--version"]])
        self.assertEqual(self.p.snapshot(), before)

    def test_a_failed_pack_install_stops_before_generation(self):
        self.p.extra_env["FAKE_FAIL"] = "install"
        result = self.deploy()
        self.assertEqual(result.returncode, 1)
        self.assertEqual([c[0] for c in self.calls()], ["--version", "install"])
        self.assertFalse(self.p.pack.exists())

    def test_dry_run_passes_through_and_writes_nothing(self):
        before = self.p.snapshot()
        result = self.deploy("--dry-run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([c[-1] for c in self.calls()[1:]], ["--dry-run", "--dry-run"])
        self.assertIn("Dry run finished", result.stdout)
        self.assertEqual(self.p.snapshot(), before)
        self.assertFalse(self.p.pack.exists())

    def test_a_second_deployment_changes_nothing_it_generated(self):
        self.assertEqual(self.deploy().returncode, 0)
        before = self.p.snapshot()
        again = self.deploy()
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertEqual(self.p.snapshot(), before)

    def test_never_reads_from_the_terminal(self):
        result = subprocess.run([sys.executable, str(DEPLOY), "--apm", str(self.apm)], env=self.p.env(),
                                capture_output=True, text=True, input="", timeout=600)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_pinned_version_matches_the_setup_design(self):
        design = (ROOT / "docs" / "setup-design.md").read_text(encoding="utf-8")
        self.assertRegex(design, rf"\| APM \| {re.escape(deploy.APM_VERSION)}[ ,]")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    unittest.main()
