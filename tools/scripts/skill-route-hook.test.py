#!/usr/bin/env python3
"""Unit and CLI tests for tools/scripts/skill-route-hook.py. Python 3.11+, stdlib only."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve().parent / "skill-route-hook.py"
CONFIG_PATH = REPO_ROOT / ".claude" / "skill-triggers.json"
SETTINGS_PATH = REPO_ROOT / ".claude" / "settings.json"


def run_hook(payload_text: str, *, extra_args: list[str] | None = None) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(SCRIPT), "--config", str(CONFIG_PATH), "--repo", str(REPO_ROOT)]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd, input=payload_text, capture_output=True, text=True, check=False)


class SkillRouteHookTest(unittest.TestCase):
    def test_inject_match(self) -> None:
        for rel in ("skills/mneves-render/SKILL.md", "HOWTO.md"):
            with self.subTest(path=rel):
                proc = run_hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": rel}}))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                data = json.loads(proc.stdout)
                out = data["hookSpecificOutput"]
                self.assertEqual(out["hookEventName"], "PreToolUse")
                self.assertNotIn("permissionDecision", out)
                self.assertTrue(out["additionalContext"])

    def test_ask_match(self) -> None:
        for rel in (".github/workflows/ci.yml", "tools/scripts/check-pr-evidence.py"):
            with self.subTest(path=rel):
                proc = run_hook(json.dumps({"tool_name": "Write", "tool_input": {"file_path": rel}}))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)["hookSpecificOutput"]
                self.assertEqual(out["permissionDecision"], "ask")
                self.assertIn("CODEOWNERS", out["permissionDecisionReason"])
                self.assertIn("sensitive-control-plane", out["additionalContext"])

    def test_combined_ask_and_inject_precedence(self) -> None:
        proc = run_hook(
            json.dumps(
                {
                    "tool_name": "MultiEdit",
                    "tool_input": {"file_path": str(REPO_ROOT / "skills/mneves-security/SKILL.md")},
                }
            )
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "ask")
        self.assertIn("skill-authoring-hygiene", out["additionalContext"])
        self.assertIn("sensitive-control-plane", out["additionalContext"])

    def test_notebook_edit_supported(self) -> None:
        proc = run_hook(
            json.dumps({"tool_name": "NotebookEdit", "tool_input": {"notebook_path": "site/demo.ipynb"}})
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertIn("site-build-freshness", out["additionalContext"])

    def test_non_matching_file_and_non_edit_tool_are_silent(self) -> None:
        for payload in (
            {"tool_name": "Edit", "tool_input": {"file_path": "README.md"}},
            {"tool_name": "Read", "tool_input": {"file_path": ".github/workflows/ci.yml"}},
            {"tool_name": "Bash", "tool_input": {"command": "echo hi"}},
        ):
            with self.subTest(payload=payload):
                proc = run_hook(json.dumps(payload))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stdout, "")

    def test_path_traversal_outside_repo_ignored(self) -> None:
        proc = run_hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "../../etc/passwd"}}))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_malformed_json_fail_open_vs_strict(self) -> None:
        soft = run_hook("{not json")
        self.assertEqual(soft.returncode, 0)
        self.assertEqual(soft.stdout, "")
        self.assertIn("invalid input JSON", soft.stderr)

        strict = run_hook("{not json", extra_args=["--strict"])
        self.assertEqual(strict.returncode, 2)
        self.assertIn("invalid input JSON", strict.stderr)

    def test_missing_config_fail_open_vs_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.json"
            payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "HOWTO.md"}})
            soft = subprocess.run(
                [sys.executable, str(SCRIPT), "--config", str(missing), "--repo", str(REPO_ROOT)],
                input=payload,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(soft.returncode, 0)
            self.assertIn("config file not found", soft.stderr)

            strict = subprocess.run(
                [sys.executable, str(SCRIPT), "--config", str(missing), "--repo", str(REPO_ROOT), "--strict"],
                input=payload,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(strict.returncode, 2)

    def test_settings_json_valid_and_wires_pre_tool_use(self) -> None:
        settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        self.assertIn("PreToolUse", settings["hooks"])
        pre = settings["hooks"]["PreToolUse"]
        self.assertTrue(
            any("skill-route-hook.py" in h["command"] and "--repo" in h["command"] for entry in pre for h in entry["hooks"])
        )
        asks = settings["permissions"]["ask"]
        for expected in (
            "Edit(.github/workflows/**)",
            "Edit(.github/CODEOWNERS)",
            "Edit(.githooks/**)",
            "Edit(.claude/skill-triggers.json)",
            "Edit(.github/pr-risk-policy.json)",
        ):
            self.assertIn(expected, asks)

    def test_self_protection_and_middle_glob(self) -> None:
        for rel in (".claude/skill-triggers.json", "tools/scripts/skill-route-hook.py", "skills/mneves-verify/SKILL.md"):
            with self.subTest(path=rel):
                proc = run_hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": rel}}))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)["hookSpecificOutput"]
                self.assertEqual(out["permissionDecision"], "ask")

    def test_symlink_escape_and_in_repo_symlink_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            outside = Path(tmp) / "outside.txt"
            root.mkdir()
            (root / ".github" / "workflows").mkdir(parents=True)
            ci_file = root / ".github" / "workflows" / "ci.yml"
            ci_file.write_text("name: CI\n", encoding="utf-8")
            outside.write_text("secret\n", encoding="utf-8")
            (root / "escape.txt").symlink_to(outside)
            (root / "alias-ci.yml").symlink_to(ci_file)

            esc_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--config", str(CONFIG_PATH), "--repo", str(root)],
                input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "escape.txt"}}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(esc_proc.returncode, 0)
            self.assertEqual(esc_proc.stdout, "")

            alias_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--config", str(CONFIG_PATH), "--repo", str(root)],
                input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "alias-ci.yml"}}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(alias_proc.returncode, 0)
            out = json.loads(alias_proc.stdout)["hookSpecificOutput"]
            self.assertEqual(out["permissionDecision"], "ask")

    def test_subdirectory_cwd_and_invalid_schema_strict(self) -> None:
        # With --repo omitted and cwd=tools/, an absolute path to repo root still fails to match without --repo;
        # passing --repo keeps tools/scripts/check-pr-evidence.py matched reliably.
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--config", str(CONFIG_PATH), "--repo", str(REPO_ROOT)],
            input=json.dumps(
                {
                    "tool_name": "Edit",
                    "cwd": str(REPO_ROOT / "tools"),
                    "tool_input": {"file_path": str(REPO_ROOT / "tools/scripts/check-pr-evidence.py")},
                }
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")

        with tempfile.TemporaryDirectory() as tmp:
            bad_cfg = Path(tmp) / "bad.json"
            bad_cfg.write_text('{"schema": "wrong", "rules": []}', encoding="utf-8")
            strict = subprocess.run(
                [sys.executable, str(SCRIPT), "--config", str(bad_cfg), "--repo", str(REPO_ROOT), "--strict"],
                input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "HOWTO.md"}}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(strict.returncode, 2)

    def test_f06_deeply_nested_json_handles_recursion_error(self) -> None:
        deep = "[" * 2000 + "]" * 2000
        soft = run_hook(deep)
        self.assertEqual(soft.returncode, 0, soft.stderr)
        self.assertEqual(soft.stdout, "")
        self.assertTrue(
            "invalid input JSON" in soft.stderr or "input JSON must be an object" in soft.stderr,
            soft.stderr,
        )

        strict = run_hook(deep, extra_args=["--strict"])
        self.assertEqual(strict.returncode, 2, strict.stderr)
        self.assertTrue(
            "invalid input JSON" in strict.stderr or "input JSON must be an object" in strict.stderr,
            strict.stderr,
        )


if __name__ == "__main__":
    unittest.main()
