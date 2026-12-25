#!/usr/bin/env python3
"""Offline tests for skills/council/scripts/agy_member.py. Python 3.11+, stdlib only."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "agy_member.py"

FAKE_AGY = r"""#!/usr/bin/env python3
import json, os, select, sys
from pathlib import Path
_ = sys.stdin.read()
cfg = json.loads((Path(__file__).resolve().parent / "fake-agy.cfg.json").read_text(encoding="utf-8"))
mode = cfg["mode"]
capture = cfg["capture"]
adc_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
oauth_path = os.path.join(os.environ["HOME"], ".gemini", "antigravity-cli", "antigravity-oauth-token")
info = {
    "disable_auto_update": os.environ.get("AGY_CLI_DISABLE_AUTO_UPDATE"),
    "adc_path": adc_path,
    "adc_exists": os.path.isfile(adc_path) if adc_path else False,
    "adc_mode": oct(os.stat(adc_path).st_mode & 0o777) if adc_path and os.path.isfile(adc_path) else None,
    "oauth_exists": os.path.isfile(oauth_path),
    "oauth_mode": oct(os.stat(oauth_path).st_mode & 0o777) if os.path.isfile(oauth_path) else None,
}
open(capture, "w", encoding="utf-8").write(json.dumps(info))
if mode == "timeout":
    select.select([], [], [], 30)
    sys.exit(0)
if mode == "non_strict":
    print(json.dumps({"event": "init", "init": {"permission_mode": "auto"}}))
    print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "bad"}}))
    sys.exit(0)
print(json.dumps({"event": "init", "init": {"permission_mode": "strict"}}))
if mode == "denied_and_finish":
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "tool", "tool_name": "read_file", "state": "ACTIVE"}}))
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "tool", "tool_name": "read_file", "state": "ERROR", "tool_info": {"error": {"message": "Permission Check Failed: permission denied"}}}}))
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 2, "step_type": "finish", "state": "DONE"}}))
elif mode == "finish_with_subagent":
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 2, "step_type": "finish", "state": "DONE", "subagent_info": {"id": "s1"}}}))
elif mode == "generic_denied":
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "tool", "tool_name": "read_file", "state": "ERROR", "tool_info": {"error": {"message": "permission check failed: access denied"}}}}))
elif mode == "tool_ran":
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "tool", "tool_name": "command", "state": "DONE"}}))
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "council answer"}}))
"""


class AgyMemberTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="council-agy-test-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.fake_home = self.base / "real-home"
        self.fake_home.mkdir(mode=0o700)
        self.fake_agy = self.base / "fake-agy"
        self.fake_agy.write_text(FAKE_AGY, encoding="utf-8")
        self.fake_agy.chmod(stat.S_IRWXU)
        self.cfg_path = self.base / "fake-agy.cfg.json"
        self.prompt = self.base / "prompt.txt"
        self.prompt.write_text("Review this plan.", encoding="utf-8")
        self.runtime = self.base / "runtime"
        self.reply = self.base / "reply.txt"
        self.log = self.base / "agy.log"

    def run_member(
        self,
        mode: str,
        *,
        timeout: int = 10,
        extra_env: dict[str, str] | None = None,
    ) -> tuple[subprocess.CompletedProcess[str], dict]:
        capture = self.base / f"capture-{mode}.json"
        self.cfg_path.write_text(json.dumps({"mode": mode, "capture": str(capture)}), encoding="utf-8")
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.fake_home),
        }
        if extra_env:
            env.update(extra_env)
        proc = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--model", "test-model",
                "--runtime", str(self.runtime),
                "--prompt", str(self.prompt),
                "--reply", str(self.reply),
                "--log", str(self.log),
                "--timeout", str(timeout),
                "--agy", str(self.fake_agy),
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        info = json.loads(capture.read_text(encoding="utf-8")) if capture.is_file() else {}
        return proc, info

    def test_valid_strict_reply_disables_auto_update_and_stages_credentials(self) -> None:
        oauth_dir = self.fake_home / ".gemini" / "antigravity-cli"
        oauth_dir.mkdir(parents=True)
        (oauth_dir / "antigravity-oauth-token").write_text("tok", encoding="utf-8")
        adc_dir = self.fake_home / ".config" / "gcloud"
        adc_dir.mkdir(parents=True)
        (adc_dir / "application_default_credentials.json").write_text("{}", encoding="utf-8")

        proc, info = self.run_member("ok", extra_env={"AGY_ADC_AUTH": "1"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.reply.read_text(encoding="utf-8"), "council answer\n")
        self.assertEqual(info["disable_auto_update"], "true")
        self.assertTrue(info["oauth_exists"])
        self.assertEqual(info["oauth_mode"], "0o600")
        self.assertTrue(info["adc_exists"])
        self.assertEqual(info["adc_mode"], "0o600")
        self.assertEqual(list(self.runtime.iterdir()), [], "staged credentials must be removed on exit")

    def test_denied_tool_case_insensitive_and_finish_done_pass(self) -> None:
        proc, _ = self.run_member("denied_and_finish")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.reply.read_text(encoding="utf-8"), "council answer\n")

    def test_non_strict_init_and_executed_tool_are_rejected(self) -> None:
        proc_ns, _ = self.run_member("non_strict")
        self.assertEqual(proc_ns.returncode, 2, proc_ns.stderr)
        self.assertEqual(list(self.runtime.iterdir()), [])
        proc_tool, _ = self.run_member("tool_ran")
        self.assertEqual(proc_tool.returncode, 2, proc_tool.stderr)
        proc_sub, _ = self.run_member("finish_with_subagent")
        self.assertEqual(proc_sub.returncode, 2, proc_sub.stderr)
        proc_den, _ = self.run_member("generic_denied")
        self.assertEqual(proc_den.returncode, 2, proc_den.stderr)

    def test_timeout_reaps_child_and_exits_3(self) -> None:
        proc, _ = self.run_member("timeout", timeout=2)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertEqual(list(self.runtime.iterdir()), [])

    def test_missing_prompt_leaves_no_runtime_dir_or_credentials(self) -> None:
        oauth_dir = self.fake_home / ".gemini" / "antigravity-cli"
        oauth_dir.mkdir(parents=True)
        (oauth_dir / "antigravity-oauth-token").write_text("tok", encoding="utf-8")
        missing_prompt = self.base / "does-not-exist.txt"
        proc = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--model", "test-model",
                "--runtime", str(self.runtime),
                "--prompt", str(missing_prompt),
                "--reply", str(self.reply),
                "--log", str(self.log),
                "--agy", str(self.fake_agy),
            ],
            env={"PATH": os.environ.get("PATH", ""), "HOME": str(self.fake_home)},
            capture_output=True, text=True,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(self.runtime.exists())

    def test_launch_failure_exits_3_and_cleans_up(self) -> None:
        oauth_dir = self.fake_home / ".gemini" / "antigravity-cli"
        oauth_dir.mkdir(parents=True)
        (oauth_dir / "antigravity-oauth-token").write_text("tok", encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--model", "test-model",
                "--runtime", str(self.runtime),
                "--prompt", str(self.prompt),
                "--reply", str(self.reply),
                "--log", str(self.log),
                "--agy", "/nonexistent/agy",
            ],
            env={"PATH": os.environ.get("PATH", ""), "HOME": str(self.fake_home)},
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn("falha ao iniciar", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(list(self.runtime.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
