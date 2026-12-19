#!/usr/bin/env python3
"""Unit and E2E tests for tools/scripts/check-pr-evidence.py. Python 3.11+, stdlib only."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve().parent / "check-pr-evidence.py"
POLICY_PATH = REPO_ROOT / ".github" / "pr-risk-policy.json"
TEMPLATE_PATH = REPO_ROOT / ".github" / "pull_request_template.md"

SPEC = importlib.util.spec_from_file_location("check_pr_evidence", SCRIPT)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def make_body(payload: dict[str, object] | str, *, prefix: str = "", suffix: str = "", fence: str = "```") -> str:
    raw = payload if isinstance(payload, str) else json.dumps(payload, indent=2)
    return f"{prefix}{fence}pr-evidence\n{raw}\n{fence}{suffix}\n"


def base_payload(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "schema": "pr-evidence-1",
        "proof_commands": [
            {
                "command": "python3 -m unittest",
                "result": "12 passed, 0 failed",
            }
        ],
        "ui_evidence": None,
        "motion_evidence": None,
        "risk_gate": "standard",
        "negative_control": None,
        "weakening_exceptions": [],
    }
    data.update(overrides)
    return data


def neg_ctrl(
    command: str = "python3 tools/scripts/check-x.test.py",
    failed_as_expected: object = True,
    observed_failure: str = "exited 1 on planted broken fixture",
) -> dict[str, object]:
    return {
        "command": command,
        "failed_as_expected": failed_as_expected,
        "observed_failure": observed_failure,
    }


class GlobMatcherTest(unittest.TestCase):
    def test_glob_edge_cases(self) -> None:
        self.assertTrue(MOD.match_glob("migrations/001.sql", "**/migrations/**"))
        self.assertTrue(MOD.match_glob("db/migrations/001.sql", "**/migrations/**"))
        self.assertTrue(MOD.match_glob("a/b/migrations/sub/001.sql", "**/migrations/**"))
        self.assertFalse(MOD.match_glob("db/mymigrations/001.sql", "**/migrations/**"))

        self.assertTrue(MOD.match_glob(".github/CODEOWNERS", ".github/**"))
        self.assertTrue(MOD.match_glob(".github/workflows/ci.yml", ".github/**"))
        self.assertFalse(MOD.match_glob("other/.github/ci.yml", ".github/**"))

        self.assertTrue(MOD.match_glob("storage.ts", "**/*storage*"))
        self.assertFalse(MOD.match_glob("src/appStorage.ts", "**/*storage*"))
        self.assertTrue(MOD.match_glob("src/appStorage.ts", "**/*storage*", ignore_case=True))
        self.assertFalse(MOD.match_glob("src/storage/index.ts", "**/*storage*"))
        self.assertTrue(MOD.match_glob("src/storage/index.ts", "**/*storage*/**"))

        self.assertTrue(MOD.match_glob("app.config.ts", "app.config.*"))
        self.assertTrue(MOD.match_glob("mobile/app.config.ts", "**/app.config.*"))
        self.assertFalse(MOD.match_glob("sub/app.config.ts", "app.config.*"))

        self.assertTrue(MOD.match_glob("a/b", "a/**/b"))
        self.assertTrue(MOD.match_glob("a/x/b", "a/**/b"))
        self.assertTrue(MOD.match_glob("a/x/y/b", "a/**/b"))
        self.assertFalse(MOD.match_glob("ab", "a/**/b"))
        self.assertFalse(MOD.match_glob("afoo/b", "a/**/b"))
        self.assertTrue(MOD.match_glob("a/x/b", "a/**/**/b"))

        self.assertTrue(MOD.match_glob("a/b.py", "a/?.py"))
        self.assertFalse(MOD.match_glob("a/bc.py", "a/?.py"))


class EvaluatePrTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policy = MOD.load_policy(POLICY_PATH)

    def test_valid_scenarios_and_template_dogfood(self) -> None:
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
        res_tpl = MOD.evaluate_pr(template, ["src/util.py"], [("src/util.py", 1, "return 1")], self.policy)
        self.assertTrue(res_tpl["ok"], res_tpl)
        self.assertEqual(res_tpl["risk_tier"], "standard")

        # Valid UI (including pending.png filename) and no-visual-change.
        ui_ok = make_body(
            base_payload(
                ui_evidence={"status": "verified", "summary": "Captured desktop/mobile pending.png in browser"}
            )
        )
        self.assertTrue(MOD.evaluate_pr(ui_ok, ["src/Button.tsx"], [], self.policy)["ok"])
        ui_none = make_body(
            base_payload(
                ui_evidence={"status": "no-visual-change", "summary": "Refactored event handler only; no pixels changed"}
            )
        )
        self.assertTrue(MOD.evaluate_pr(ui_none, ["src/Button.tsx"], [], self.policy)["ok"])
        self.assertTrue(MOD.evaluate_pr(template, ["site/README.md"], [], self.policy)["ok"])

        # Valid motion (video and no-motion-change).
        motion_ok = make_body(
            base_payload(
                motion_evidence={
                    "status": "verified",
                    "kind": "video",
                    "summary": "Recorded demo.mp4 at 60 fps and inspected playback",
                }
            )
        )
        self.assertTrue(MOD.evaluate_pr(motion_ok, ["src/animations/spring.ts"], [], self.policy)["ok"])
        motion_none = make_body(
            base_payload(
                motion_evidence={
                    "status": "no-motion-change",
                    "kind": "none",
                    "summary": "Updated comment only; animation curves untouched",
                }
            )
        )
        self.assertTrue(MOD.evaluate_pr(motion_none, ["src/animations/spring.ts"], [], self.policy)["ok"])

        # Valid high-risk + verification + weakening acknowledgment.
        full_ok = make_body(
            base_payload(
                risk_gate="human-review-required",
                negative_control=neg_ctrl(),
                weakening_exceptions=["py-test-skip", "ts-as-any"],
            )
        )
        res_full = MOD.evaluate_pr(
            full_ok,
            ["tools/scripts/check-x.py", "tests/test_app.py", "src/util.ts"],
            [
                ("tests/test_app.py", 3, "pytest.skip('later')"),
                ("src/util.ts", 4, "const x = y as any;"),
            ],
            self.policy,
        )
        self.assertTrue(res_full["ok"], res_full)
        self.assertEqual(res_full["risk_tier"], "high-risk-human-gate")

        # Docs (.md) are never scanned for weakening patterns.
        res_doc = MOD.evaluate_pr(
            template, ["docs/guide.md"], [("docs/guide.md", 1, "avoid `as any` and `--no-verify`")], self.policy
        )
        self.assertTrue(res_doc["ok"], res_doc)

    def test_fence_extraction_edge_cases_and_linear_time(self) -> None:
        valid_json = json.dumps(base_payload())
        bad_bodies = [
            "## Problem\n\nNo fence here.\n",
            make_body(valid_json) + "\n" + make_body(valid_json),
            f"```pr-evidence\n{valid_json}\n",
            f"<!--\n```pr-evidence\n{valid_json}\n```\n-->\n",
            f"````markdown\n```pr-evidence\n{valid_json}\n```\n````\n",
            f"- [ ] Pending\n  ```pr-evidence\n{valid_json}\n  ```\n",
            f"> ```pr-evidence\n> {valid_json}\n> ```\n",
            f"    ```pr-evidence\n    {valid_json}\n    ```\n",
            f" ```pr-evidence\n{valid_json}\n ```\n",
            f"Inline ```pr-evidence``` {valid_json}\n",
            f"```pr-evidence\n{valid_json}\n```\x0c\n",
        ]
        for body in bad_bodies:
            with self.subTest(body=body[:50]):
                res = MOD.evaluate_pr(body, ["src/util.py"], [], self.policy)
                self.assertFalse(res["ok"], res)

        # CRLF and CR line endings normalize per CommonMark; raw CR inside a JSON string fails.
        crlf_body = make_body(valid_json).replace("\n", "\r\n")
        self.assertTrue(MOD.evaluate_pr(crlf_body, ["src/util.py"], [], self.policy)["ok"])
        cr_eol_body = make_body(valid_json).replace("\n", "\r")
        self.assertTrue(MOD.evaluate_pr(cr_eol_body, ["src/util.py"], [], self.policy)["ok"])
        raw_cr_in_str = (
            '```pr-evidence\n'
            '{"schema":"pr-evidence-1","proof_commands":[{"command":"a\rb","result":"1 passed"}],'
            '"risk_gate":"standard","weakening_exceptions":[]}\n'
            '```\n'
        )
        self.assertFalse(MOD.evaluate_pr(raw_cr_in_str, ["src/util.py"], [], self.policy)["ok"])

        # Tilde fence works at column 0.
        self.assertTrue(MOD.evaluate_pr(make_body(valid_json, fence="~~~"), ["src/util.py"], [], self.policy)["ok"])

        # Linear-time fence extraction on pathological repeated '[' and '`' runs.
        evil_body = ("[" * 8000) + ("`" * 4000) + "\n" + make_body(valid_json)
        t0 = time.monotonic()
        res_fast = MOD.evaluate_pr(evil_body, ["src/util.py"], [], self.policy)
        elapsed = time.monotonic() - t0
        self.assertTrue(res_fast["ok"], res_fast)
        self.assertLess(elapsed, 0.5, f"fence extraction too slow: {elapsed:.3f}s")

    def test_strict_json_and_field_rejections(self) -> None:
        raw_bad_json = [
            '{"schema":"pr-evidence-1","schema":"pr-evidence-1","proof_commands":[{"command":"pytest","result":"1 passed"}],"risk_gate":"standard","weakening_exceptions":[]}',
            '{"schema":"pr-evidence-1","proof_commands":[{"command":"pytest","result":"1 passed"}],"risk_gate":"standard","weakening_exceptions":[],"extra":NaN}',
            '{"schema":"pr-evidence-1","proof_commands":[{"command":"pytest","result":"1 passed"}],"risk_gate":"standard","weakening_exceptions":[],"extra":Infinity}',
            '[]',
        ]
        for raw in raw_bad_json:
            with self.subTest(raw=raw[:60]):
                res = MOD.evaluate_pr(make_body(raw), ["src/util.py"], [], self.policy)
                self.assertFalse(res["ok"], res)

        invalid_payloads: list[tuple[dict[str, object], list[str]]] = [
            (base_payload(schema="pr-evidence-2"), ["src/util.py"]),
            (base_payload(extra_key="nope"), ["src/util.py"]),
            (base_payload(proof_commands=[]), ["src/util.py"]),
            (base_payload(proof_commands=[{"command": "pytest", "result": "1 passed", "x": 1}]), ["src/util.py"]),
            (base_payload(proof_commands=[{"command": "TBD", "result": "1 passed"}]), ["src/util.py"]),
            (base_payload(proof_commands=[{"command": "pytest", "result": "tests pass"}]), ["src/util.py"]),
            (base_payload(proof_commands=[{"command": "pytest", "result": "everything looks totally fine"}]), ["src/util.py"]),
            (base_payload(ui_evidence={"status": "not-applicable", "summary": ""}), ["src/Button.tsx"]),
            (base_payload(ui_evidence=None), ["src/Button.tsx"]),
            (base_payload(ui_evidence={"status": "verified", "summary": "unavailable"}), ["src/util.py"]),
            (base_payload(motion_evidence={"status": "verified", "kind": "screenshot", "summary": "static screenshot only"}), ["src/animations/spring.ts"]),
            (base_payload(motion_evidence={"status": "not-applicable", "kind": "none", "summary": ""}), ["src/animations/spring.ts"]),
            (base_payload(motion_evidence={"status": "no-motion-change", "kind": "video", "summary": "no motion change here"}), ["src/util.py"]),
            (base_payload(risk_gate="standard"), [".github/CODEOWNERS"]),
            (base_payload(risk_gate="auto-merge"), ["src/util.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=None), ["tools/scripts/check-x.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=neg_ctrl(failed_as_expected=1)), ["tools/scripts/check-x.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=neg_ctrl(failed_as_expected="true")), ["tools/scripts/check-x.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=neg_ctrl(failed_as_expected=False)), ["tools/scripts/check-x.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=neg_ctrl(observed_failure="not yet run")), ["tools/scripts/check-x.py"]),
            (base_payload(risk_gate="human-review-required", negative_control=neg_ctrl(observed_failure="ran fine without issues")), ["tools/scripts/check-x.py"]),
            (base_payload(weakening_exceptions="py-test-skip"), ["src/util.py"]),
        ]
        for payload, files in invalid_payloads:
            with self.subTest(payload=payload, files=files):
                res = MOD.evaluate_pr(make_body(payload), files, [], self.policy)
                self.assertFalse(res["ok"], res)

        # Missing block still reports accurate risk_tier and unacknowledged_weakening.
        res_missing = MOD.evaluate_pr(
            "no block",
            [".github/CODEOWNERS", "tests/test_app.py"],
            [("tests/test_app.py", 1, "pytest.skip('x')")],
            self.policy,
        )
        self.assertFalse(res_missing["ok"])
        self.assertEqual(res_missing["risk_tier"], "high-risk-human-gate")
        self.assertTrue(any(f["id"] == "py-test-skip" for f in res_missing["unacknowledged_weakening"]))

    def test_weakening_patterns_and_exact_ascii_ids(self) -> None:
        samples = [
            ("src/app.test.ts", "test.skip('flaky', () => {})", "js-test-skip"),
            ("tests/test_app.py", "@pytest.mark.skip(reason='later')", "py-test-skip"),
            ("tests/test_app.py", "@unittest.skipIf(True, 'skip')", "py-test-skip"),
            ("tests/test_app.py", "pytest.skip('skip')", "py-test-skip"),
            ("tests/test_app.py", "self.skipTest('skip')", "py-test-skip"),
            (".github/workflows/ci.yml", "continue-on-error: true", "gha-continue-on-error"),
            ("tools/run.sh", "cmd || true", "shell-swallow-failure"),
            ("tools/run.sh", "cmd || :", "shell-swallow-failure"),
            ("tools/run.sh", "set +e", "shell-swallow-failure"),
            ("tools/run.sh", "git commit --no-verify -m x", "git-no-verify"),
            ("src/util.ts", "const x = y as any;", "ts-as-any"),
            ("tests/test_wait.py", "time.sleep(2)", "blind-sleep-in-tests"),
        ]
        empty_exc_body = make_body(
            base_payload(risk_gate="human-review-required", negative_control=neg_ctrl())
        )
        for fpath, line, expected_id in samples:
            with self.subTest(pattern=expected_id, line=line):
                res = MOD.evaluate_pr(empty_exc_body, [fpath], [(fpath, 10, line)], self.policy)
                self.assertFalse(res["ok"], res)
                self.assertTrue(any(f["id"] == expected_id for f in res["unacknowledged_weakening"]), res)

        skip_line = [("tests/test_app.py", 3, "pytest.skip('later')")]
        bad_exc_lists = [
            ["PY-TEST-SKIP"],
            ["py-test-s\u212aip"],
            ["[test_app.py](#py-test-skip)"],
            ["_py-test-skip"],
            ["py-test-skip_"],
            ["py-test-skip", "py-test-skip"],
            ["py-test-skip", "unexpected-id"],
        ]
        for exc_list in bad_exc_lists:
            with self.subTest(weakening_exceptions=exc_list):
                body = make_body(
                    base_payload(negative_control=neg_ctrl(), weakening_exceptions=exc_list)
                )
                self.assertFalse(MOD.evaluate_pr(body, ["tests/test_app.py"], skip_line, self.policy)["ok"])

    def test_f01_skill_route_hook_parity_and_f05_ci_trigger(self) -> None:
        codeowners = (REPO_ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        self.assertIn("/tools/scripts/skill-route-hook.py", codeowners)
        ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("types: [opened, synchronize, reopened, edited, ready_for_review]", ci)
        res = MOD.evaluate_pr(
            make_body(base_payload()), ["tools/scripts/skill-route-hook.py"], [], self.policy
        )
        self.assertFalse(res["ok"], res)
        self.assertEqual(res["risk_tier"], "high-risk-human-gate")
        self.assertIn("tools/scripts/skill-route-hook.py", res["verification_files"])
        self.assertIn("tools/scripts/skill-route-hook.py", res["high_risk_files"])

    def test_f04_f07_diff_header_spoof_form_feed_and_bare_cr(self) -> None:
        spoof_diff = (
            "diff --git a/tools/run.sh b/tools/run.sh\n"
            "index 1111111..2222222 100644\n"
            "--- a/tools/run.sh\n"
            "+++ b/tools/run.sh\n"
            "@@ -1,0 +1,2 @@\n"
            "++++ b/docs/fake.md\n"
            "+cmd || true\n"
        )
        files, added = MOD.parse_unified_diff(spoof_diff)
        self.assertEqual(files, ["tools/run.sh"])
        self.assertEqual(added, [("tools/run.sh", 1, "+++ b/docs/fake.md"), ("tools/run.sh", 2, "cmd || true")])
        res_spoof = MOD.evaluate_pr(make_body(base_payload()), files, added, self.policy)
        self.assertFalse(res_spoof["ok"], res_spoof)
        self.assertTrue(any(f["id"] == "shell-swallow-failure" for f in res_spoof["unacknowledged_weakening"]))

        ff_diff = (
            "diff --git a/tests/test_ff.py b/tests/test_ff.py\n"
            "index 1111111..2222222 100644\n"
            "--- a/tests/test_ff.py\n"
            "+++ b/tests/test_ff.py\n"
            "@@ -1,0 +1,2 @@\n"
            "+# \x0c page break\n"
            "+pytest.skip('later')\n"
        )
        ff_files, ff_added = MOD.parse_unified_diff(ff_diff)
        self.assertEqual(ff_files, ["tests/test_ff.py"])
        self.assertEqual(len(ff_added), 2)
        res_ff = MOD.evaluate_pr(
            make_body(base_payload(negative_control=neg_ctrl())), ff_files, ff_added, self.policy
        )
        self.assertFalse(res_ff["ok"], res_ff)
        self.assertTrue(any(f["id"] == "py-test-skip" for f in res_ff["unacknowledged_weakening"]))

        with tempfile.TemporaryDirectory() as tmp:
            cr_diff = Path(tmp) / "cr.diff"
            cr_diff.write_bytes(
                b"diff --git a/tests/test_cr.py b/tests/test_cr.py\n"
                b"index 1111111..2222222 100644\n"
                b"--- a/tests/test_cr.py\n"
                b"+++ b/tests/test_cr.py\n"
                b"@@ -1,0 +1,2 @@\n"
                b"+# \r bare cr\n"
                b"+pytest.skip('later')\n"
            )
            env = os.environ.copy()
            env["PR_BODY"] = make_body(base_payload(negative_control=neg_ctrl()))
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(cr_diff), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
            self.assertIn("py-test-skip", proc.stdout)

    def test_f06_invalid_utf8_diff_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_diff = Path(tmp) / "bad.diff"
            bad_diff.write_bytes(b"\xff\xfe\x00invalid utf-8")
            env = os.environ.copy()
            env["PR_BODY"] = make_body(base_payload())
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(bad_diff), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)


class CliGitE2ETest(unittest.TestCase):
    def test_cli_git_diff_rename_spaces_and_ref_injection_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "tests").mkdir()
            (repo / "tests" / "test_old.py").write_text("def test_ok(): pass\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
            base_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()

            subprocess.run(["git", "checkout", "-b", "feat"], cwd=repo, check=True, capture_output=True)
            (repo / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "change"], cwd=repo, check=True, capture_output=True)
            head_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()

            env = os.environ.copy()
            env["PR_BODY"] = make_body(base_payload())
            ok_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", head_sha, "--pr-body-env", "PR_BODY", "--json"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr + ok_proc.stdout)
            payload = json.loads(ok_proc.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["changed_files"], ["src/a.py"])

            subprocess.run(["git", "checkout", "-b", "rename-feat", base_sha], cwd=repo, check=True, capture_output=True)
            (repo / "docs").mkdir()
            subprocess.run(["git", "mv", "tests/test_old.py", "docs/archive.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "rename"], cwd=repo, check=True, capture_output=True)
            rename_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()
            ren_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", rename_sha, "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ren_proc.returncode, 1, ren_proc.stderr + ren_proc.stdout)
            self.assertIn("tests/test_old.py", ren_proc.stdout)

            bad_ref = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", "--evil", "--head", head_sha, "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_ref.returncode, 2, bad_ref.stderr + bad_ref.stdout)

            empty_env = os.environ.copy()
            empty_env["PR_BODY"] = ""
            empty_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", head_sha, "--pr-body-env", "PR_BODY"],
                env=empty_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(empty_proc.returncode, 1, empty_proc.stderr + empty_proc.stdout)
            self.assertIn("missing 'pr-evidence' fenced JSON block", empty_proc.stdout)

            unset_env = os.environ.copy()
            unset_env.pop("PR_BODY", None)
            unset_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", head_sha, "--pr-body-env", "PR_BODY"],
                env=unset_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(unset_proc.returncode, 2, unset_proc.stderr + unset_proc.stdout)

            del_diff = (
                'diff --git "a/tests/my test.py" "b/tests/my test.py"\n'
                "deleted file mode 100644\n"
                "index 1111111..0000000\n"
                '--- "a/tests/my test.py"\n'
                "+++ /dev/null\n"
                "@@ -1 +0,0 @@\n"
                "-def test_ok(): pass\n"
            )
            del_file = repo / "deleted.diff"
            del_file.write_text(del_diff, encoding="utf-8")
            del_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(del_file), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(del_proc.returncode, 1, del_proc.stderr + del_proc.stdout)
            self.assertIn("tests/my test.py", del_proc.stdout)


if __name__ == "__main__":
    unittest.main()
