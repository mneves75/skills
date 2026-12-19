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
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve().parent / "check-pr-evidence.py"
POLICY_PATH = REPO_ROOT / ".github" / "pr-risk-policy.json"

SPEC = importlib.util.spec_from_file_location("check_pr_evidence", SCRIPT)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def make_diff(path: str, added_lines: list[str]) -> str:
    body = "\n".join(f"+{line}" for line in added_lines)
    return (
        f"diff --git a/{path} b/{path}\n"
        f"index 1111111..2222222 100644\n"
        f"--- a/{path}\n"
        f"+++ b/{path}\n"
        f"@@ -1,0 +1,{len(added_lines)} @@\n"
        f"{body}\n"
    )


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

        # Middle ** must match zero or more full segments only.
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

    def test_valid_standard_pr_passes(self) -> None:
        body = (
            "## Problem & Solution\n\nUpdated helper.\n\n"
            "## Proof\n\nRan `python3 -m unittest` -> 12 passed, 0 failed.\n"
        )
        res = MOD.evaluate_pr(body, ["src/util.py"], [("src/util.py", 1, "return 1")], self.policy)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["risk_tier"], "standard")

    def test_missing_or_vacuous_proof_fails(self) -> None:
        cases = [
            "## Problem\n\nNo proof section here.\n",
            "## Proof\n\n<!-- replace with proof commands -->\n",
            "## Proof\n\n- [ ] Ran tests\n- [ ] Checked output\n",
            "## Proof\n\nTBD\n",
            "## Proof\n\ntests pass\n",
            "## Proof\n\nEverything works smoothly and looks totally fine today.\n",
            "## Proof\n\nChecked read/write behavior across the module.\n",
            "## Proof\n\nVerified locally and/or checked things thoroughly.\n",
            "## Proof\n\nChecked `   ` and nothing else concrete.\n",
            "## Proof\n\nChecked `   ` and `   ` with no details.\n",
            "## Proof\n\nChecked ```   ``` and ```   ``` with no details.\n",
            "## Proof\n ## Attribution\nRan `pytest` -> 10 passed.\n",
        ]
        for body in cases:
            with self.subTest(body=body):
                res = MOD.evaluate_pr(body, ["src/util.py"], [], self.policy)
                self.assertFalse(res["ok"], res)

    def test_ui_file_requires_visual_evidence_and_ignores_negations(self) -> None:
        no_visual = "## Proof\n\nRan `bun test` -> 5 passed, 0 failed.\n"
        res_fail = MOD.evaluate_pr(no_visual, ["src/Button.tsx"], [], self.policy)
        self.assertFalse(res_fail["ok"])
        self.assertTrue(any("UI files changed" in e for e in res_fail["errors"]), res_fail["errors"])

        for bad_visual in (
            "## Proof\n\nRan `bun test` (5 passed). Did not take screenshot.\n",
            "## Proof\n\nRan `bun test` (5 passed). Screenshot: none.\n",
            "## Proof\n\nRan `bun test` (5 passed). Screenshot is not available.\n",
            "## Proof\n\nRan `bun test` (5 passed). Screenshot: unavailable.\n",
        ):
            with self.subTest(bad_visual=bad_visual):
                res_neg = MOD.evaluate_pr(bad_visual, ["src/Button.tsx"], [], self.policy)
                self.assertFalse(res_neg["ok"], res_neg)

        for ok_visual in (
            "## Proof\n\nRan `bun test` (5 passed) and verified desktop + mobile browser screenshots.\n",
            "## Proof\n\nRan `bun test` (5 passed). No visual change.\n",
        ):
            with self.subTest(ok_visual=ok_visual):
                res_ok = MOD.evaluate_pr(ok_visual, ["src/Button.tsx"], [], self.policy)
                self.assertTrue(res_ok["ok"], res_ok)

        doc_only = MOD.evaluate_pr(no_visual, ["site/README.md"], [], self.policy)
        self.assertTrue(doc_only["ok"], doc_only)

    def test_motion_file_rejects_static_screenshot_and_negated_video(self) -> None:
        for bad_motion in (
            "## Proof\n\nChecked before/after screenshots with `playwright` (exit 0).\n",
            "## Proof\n\nRan `bun test` (1 passed). Did not record video; only static screenshot.\n",
            "## Proof\n\nRan `bun test` (1 passed). Video: not recorded.\n",
            "## Proof\n\nRan `bun test` (1 passed). Video: n/a.\n",
            "## Proof\n\nRan `bun test` (1 passed). Video: unavailable.\n",
        ):
            with self.subTest(bad_motion=bad_motion):
                res_neg = MOD.evaluate_pr(bad_motion, ["src/animations/spring.ts"], [], self.policy)
                self.assertFalse(res_neg["ok"], res_neg)
                self.assertTrue(any("motion/animation" in e for e in res_neg["errors"]), res_neg["errors"])

        for ok_motion in (
            "## Proof\n\nRecorded `demo.mp4` video and inspected frame playback at 60 fps.\n",
            "## Proof\n\nRan `bun test` (1 passed). No motion change.\n",
        ):
            with self.subTest(ok_motion=ok_motion):
                res_ok = MOD.evaluate_pr(ok_motion, ["src/animations/spring.ts"], [], self.policy)
                self.assertTrue(res_ok["ok"], res_ok)

    def test_verification_file_requires_negative_control(self) -> None:
        for path in ("tools/scripts/check-x.py", ".github/pr-risk-policy.json", "skills/mneves-verify/SKILL.md"):
            with self.subTest(path=path):
                no_int = "## Proof\n\nRan `python3 tools/scripts/check-x.test.py` -> 3 passed.\n"
                res_fail = MOD.evaluate_pr(no_int, [path], [], self.policy)
                self.assertFalse(res_fail["ok"])
                self.assertTrue(any("Verification Integrity" in e for e in res_fail["errors"]), res_fail["errors"])

                with_int = (
                    "## Proof\n\nRan `python3 tools/scripts/check-x.test.py` -> 3 passed.\n\n"
                    "## Verification Integrity & Risk\n\n"
                    "- Risk-Gate: human-review-required\n"
                    "- Weakening-Exceptions: none\n"
                    "- Negative-Control: `python3 tools/scripts/check-x.test.py` exits 1 on planted broken fixture\n"
                )
                res_ok = MOD.evaluate_pr(with_int, [path], [], self.policy)
                self.assertTrue(res_ok["ok"], res_ok)

    def test_weakening_patterns_require_exact_finding_id_not_basename(self) -> None:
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
        # Mentioning basename or `none` must NOT waive weakening patterns.
        unlisted_body = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n"
            "- Risk-Gate: human-review-required\n"
            "- Weakening-Exceptions: none\n"
            "- Negative-Control: `pytest` exits 1 when planted broken fixture is added\n"
        )
        for fpath, line, expected_id in samples:
            with self.subTest(pattern=expected_id, line=line):
                res = MOD.evaluate_pr(unlisted_body, [fpath], [(fpath, 10, line)], self.policy)
                self.assertFalse(res["ok"], res)
                self.assertTrue(
                    any(f["id"] == expected_id for f in res["unacknowledged_weakening"]),
                    res,
                )

        # Acknowledged by exact finding id (plain or single-backticked) + concrete negative control passes.
        ack_body = (
            "## Proof\n\nRan `bun test` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n"
            "- Weakening-Exceptions: `ts-as-any`\n"
            "- Negative-Control: `bun run typecheck` exits 1 on planted invalid type\n"
        )
        res_ack = MOD.evaluate_pr(
            ack_body, ["src/util.ts"], [("src/util.ts", 4, "const x = y as any;")], self.policy
        )
        self.assertTrue(res_ack["ok"], res_ack)

        # Docs (.md) are never scanned for weakening patterns.
        doc_body = "## Proof\n\nRan `check-catalog-hygiene.py` -> OK (0 errors).\n"
        res_doc = MOD.evaluate_pr(
            doc_body, ["docs/guide.md"], [("docs/guide.md", 1, "avoid `as any` and `--no-verify`")], self.policy
        )
        self.assertTrue(res_doc["ok"], res_doc)

    def test_f01_skill_route_hook_parity_across_governance(self) -> None:
        codeowners = (REPO_ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        self.assertIn("/tools/scripts/skill-route-hook.py", codeowners)
        no_int = "## Proof\n\nRan `python3 tools/scripts/skill-route-hook.test.py` -> 12 passed.\n"
        res = MOD.evaluate_pr(no_int, ["tools/scripts/skill-route-hook.py"], [], self.policy)
        self.assertFalse(res["ok"], res)
        self.assertEqual(res["risk_tier"], "high-risk-human-gate")
        self.assertIn("tools/scripts/skill-route-hook.py", res["verification_files"])
        self.assertIn("tools/scripts/skill-route-hook.py", res["high_risk_files"])

    def test_structured_weakening_exceptions_and_negative_control(self) -> None:
        skip_line = [("tests/test_app.py", 3, "pytest.skip('later')")]
        bad_exceptions = (
            "[test_app.py](#py-test-skip)",
            "_py-test-skip",
            "py-test-skip_",
            "my-py-test-skip-note",
            "none",
            "none, py-test-skip",
            "py-test-skip, ",
            "<strong>py-test-skip</strong>",
            "documented py-test-skip in prose",
            "PY-TEST-SKIP",
            "py-test-s\u212aip",
            "py-test-skip, py-test-skip",
            "py-test-skip, unknown-rule-id",
        )
        for exc_val in bad_exceptions:
            with self.subTest(weakening_exceptions=exc_val):
                body = (
                    "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
                    "## Verification Integrity & Risk\n\n"
                    f"- Weakening-Exceptions: {exc_val}\n"
                    "- Negative-Control: `pytest` exits 1 on planted broken input\n"
                )
                self.assertFalse(MOD.evaluate_pr(body, ["tests/test_app.py"], skip_line, self.policy)["ok"], exc_val)

        multi_ok = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n"
            "- Weakening-Exceptions: `py-test-skip`, git-no-verify\n"
            "- Negative-Control: `check-pr-evidence.py` exits 1 when `py-test-skip` is omitted\n"
        )
        self.assertTrue(
            MOD.evaluate_pr(
                multi_ok,
                ["tests/test_app.py", "tools/run.sh"],
                skip_line + [("tools/run.sh", 2, "git commit --no-verify -m x")],
                self.policy,
            )["ok"]
        )

        bad_controls = (
            "-No negative control was run.",
            "**not run** (`pytest` exit 1)",
            "I skipped running `pytest` today.",
            "`pytest` negative control wasn't run.",
            "`pytest` negative control not yet run.",
            "Checked `   ` and `   ` with no details.",
            "Checked ```   ``` and ```   ``` with no details.",
            "[Unspecified failure case](https://host/(x)/check.py)",
            "none",
            "N/A",
            "`x` exit 1",
            "Verified that invalid input fails when tested locally.",
            "[broken fails](https://example.com)",
        )
        for ctrl in bad_controls:
            with self.subTest(negative_control=ctrl):
                body = (
                    "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
                    "## Verification Integrity & Risk\n\n"
                    "- Risk-Gate: human-review-required\n"
                    f"- Negative-Control: {ctrl}\n"
                )
                self.assertFalse(MOD.evaluate_pr(body, ["tools/scripts/check-x.py"], [], self.policy)["ok"], ctrl)

        # Concrete command describing unchecked checkbox, skipped test, or unverified field must PASS.
        for ok_ctrl_val in (
            "`check.py` exits 1 on a planted skipped test when checkbox is not checked",
            "`pytest` exits 1 if a required field is not verified",
        ):
            with self.subTest(ok_ctrl=ok_ctrl_val):
                ok_ctrl = (
                    "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
                    "## Verification Integrity & Risk\n\n"
                    "- Risk-Gate: human-review-required\n"
                    f"- Negative-Control: {ok_ctrl_val}\n"
                )
                self.assertTrue(MOD.evaluate_pr(ok_ctrl, ["tools/scripts/check-x.py"], [], self.policy)["ok"])

    def test_structured_fields_reject_duplicates_and_masked_locations(self) -> None:
        dup_proof = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Proof\n\nRan `pytest` -> 2 passed.\n"
        )
        self.assertFalse(MOD.evaluate_pr(dup_proof, ["src/util.py"], [], self.policy)["ok"])

        dup_proof_closing_hash = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Proof ##\n"
        )
        self.assertFalse(MOD.evaluate_pr(dup_proof_closing_hash, ["src/util.py"], [], self.policy)["ok"])

        dup_int = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n- Risk-Gate: human-review-required\n\n"
            "## Verification Integrity & Risk\n\n- Risk-Gate: human-review-required\n"
        )
        self.assertFalse(MOD.evaluate_pr(dup_int, [".github/CODEOWNERS"], [], self.policy)["ok"])

        dup_field = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n"
            "- Risk-Gate: human-review-required\n"
            "- Risk-Gate: standard\n"
        )
        self.assertFalse(MOD.evaluate_pr(dup_field, [".github/CODEOWNERS"], [], self.policy)["ok"])

        masked_bodies = (
            "<!-- Risk-Gate: human-review-required -->\n",
            "```text\nRisk-Gate: human-review-required\n```\n",
            "> Risk-Gate: human-review-required\n",
            "> Pending\nRisk-Gate: human-review-required\n",
            "- [ ] Risk-Gate: human-review-required\n",
            "- [ ] Pending\n  Risk-Gate: human-review-required\n",
            "  Risk-Gate: human-review-required\n",
            "    Risk-Gate: human-review-required\n",
        )
        for snippet in masked_bodies:
            with self.subTest(snippet=snippet):
                body = (
                    "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
                    f"## Verification Integrity & Risk\n\n{snippet}"
                )
                self.assertFalse(MOD.evaluate_pr(body, [".github/CODEOWNERS"], [], self.policy)["ok"], snippet)

    def test_f03_offset_preservation_and_multiline_comment_heading(self) -> None:
        fenced_then_valid = (
            "## Notes\n\n```markdown\nline one longer text\n## Proof\nTBD\n```\n\n"
            "## Proof\n\nRan `python3 -m unittest` -> 10 passed, 0 failed.\n"
        )
        res_ok = MOD.evaluate_pr(fenced_then_valid, ["src/util.py"], [], self.policy)
        self.assertTrue(res_ok["ok"], res_ok)

        commented_proof = (
            "<!--\n## Proof\n\nRan `python3 -m unittest` -> 10 passed, 0 failed.\n-->\n"
        )
        res_bad = MOD.evaluate_pr(commented_proof, ["src/util.py"], [], self.policy)
        self.assertFalse(res_bad["ok"], res_bad)

        comment_fence_bleed = (
            "## Proof\n<!--\n```\n-->\n\n## Attribution\nRan `pytest` -> 10 passed.\n"
        )
        res_bleed = MOD.evaluate_pr(comment_fence_bleed, ["src/util.py"], [], self.policy)
        self.assertFalse(res_bleed["ok"], res_bleed)

        inline_heading_comment = (
            "## Proof <!--\nRan `pytest` -> 10 passed, 0 failed.\n-->\n"
        )
        res_inline = MOD.evaluate_pr(inline_heading_comment, ["src/util.py"], [], self.policy)
        self.assertFalse(res_inline["ok"], res_inline)

    def test_f10_crlf_and_mixed_line_endings(self) -> None:
        crlf_ok = "## Proof\r\n\r\nRan `pytest` -> 10 passed, 0 failed.\r\n"
        self.assertTrue(MOD.evaluate_pr(crlf_ok, ["src/util.py"], [], self.policy)["ok"])

        mixed_bleed = "## Proof\r\n\n## Attribution\nRan `pytest` -> 10 passed.\n"
        self.assertFalse(MOD.evaluate_pr(mixed_bleed, ["src/util.py"], [], self.policy)["ok"])

    def test_f08_fenced_only_proof_section(self) -> None:
        fenced_ok = "## Proof\n\n```text\n10 passed, 0 failed\n```\n"
        self.assertTrue(MOD.evaluate_pr(fenced_ok, ["src/util.py"], [], self.policy)["ok"])

        fenced_empty = "## Proof\n\n```text\nhello world\n```\n"
        self.assertFalse(MOD.evaluate_pr(fenced_empty, ["src/util.py"], [], self.policy)["ok"])

    def test_f04_added_lines_looking_like_diff_headers_stay_in_hunk(self) -> None:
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
        body = "## Proof\n\nRan `bash tools/run.sh` -> exit 0.\n"
        res = MOD.evaluate_pr(body, files, added, self.policy)
        self.assertFalse(res["ok"], res)
        self.assertTrue(any(f["id"] == "shell-swallow-failure" for f in res["unacknowledged_weakening"]), res)

    def test_f07_form_feed_in_hunk_does_not_exhaust_counter(self) -> None:
        ff_diff = (
            "diff --git a/tests/test_ff.py b/tests/test_ff.py\n"
            "index 1111111..2222222 100644\n"
            "--- a/tests/test_ff.py\n"
            "+++ b/tests/test_ff.py\n"
            "@@ -1,0 +1,2 @@\n"
            "+# \x0c page break\n"
            "+pytest.skip('later')\n"
        )
        files, added = MOD.parse_unified_diff(ff_diff)
        self.assertEqual(files, ["tests/test_ff.py"])
        self.assertEqual(len(added), 2)
        body = (
            "## Proof\n\nRan `pytest` -> 1 passed.\n\n"
            "## Verification Integrity & Risk\n\n"
            "- Negative-Control: `pytest` exits 1 on planted broken input\n"
        )
        res = MOD.evaluate_pr(body, files, added, self.policy)
        self.assertFalse(res["ok"], res)
        self.assertTrue(any(f["id"] == "py-test-skip" for f in res["unacknowledged_weakening"]), res)

        # Bare CR inside a raw-bytes diff file must not trigger universal-newline splitting.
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
            env["PR_BODY"] = body
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--diff-file",
                    str(cr_diff),
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
            self.assertIn("py-test-skip", proc.stdout)

    def test_f05_ci_triggers_on_pr_body_edit(self) -> None:
        ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("types: [opened, synchronize, reopened, edited, ready_for_review]", ci)

    def test_f06_invalid_utf8_diff_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_diff = Path(tmp) / "bad.diff"
            bad_diff.write_bytes(b"\xff\xfe\x00invalid utf-8")
            env = os.environ.copy()
            env["PR_BODY"] = "## Proof\n\nRan `pytest` -> 1 passed.\n"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--diff-file",
                    str(bad_diff),
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)

    def test_high_risk_paths_negations_and_comment_false_positive(self) -> None:
        high_risk_samples = [
            ".github/CODEOWNERS",
            ".github/workflows/ci.yml",
            "skills/mneves-security/SKILL.md",
            "skills/mneves-production-readiness/SKILL.md",
            "ios/Podfile.lock",
            "src/auth.ts",
            "db/migrations/001.sql",
        ]
        for path in high_risk_samples:
            with self.subTest(path=path):
                bad_risk_bodies = (
                    (
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: standard\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                    (
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: auto-merge\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                    (
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: human-review-required (trailing note)\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                    (
                        "## Notes\n\nRisk-Gate: standard\n\n"
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: human-review-required\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                    (
                        "## Notes\n\n__Risk-Gate:__ standard\n\n"
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: human-review-required\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                    (
                        "## Locked Decisions\n\n- [x] `standard`\n\n"
                        "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                        "## Verification Integrity & Risk\n\n"
                        "- Risk-Gate: human-review-required\n"
                        "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                    ),
                )
                for bad_body in bad_risk_bodies:
                    res_bad = MOD.evaluate_pr(bad_body, [path], [], self.policy)
                    self.assertFalse(res_bad["ok"], res_bad)
                    self.assertEqual(res_bad["risk_tier"], "high-risk-human-gate")

                # Prose mentioning auto-merge: true, unrelated checked item, and bold Risk-Gate key must PASS.
                comment_ok = (
                    "<!-- never write: Risk-Gate: standard -->\n"
                    "## Problem & Solution\n\nFixed bug where auto-merge: true could bypass review.\n\n"
                    "## Notes\n\n- [x] low latency verified\n\n"
                    "## Proof\n\nRan `python3 -m unittest` -> 5 passed.\n\n"
                    "## Verification Integrity & Risk\n\n"
                    "- **Risk-Gate:** human-review-required\n"
                    "- Negative-Control: `python3 -m unittest` exits 1 on planted broken input\n"
                )
                res_ok = MOD.evaluate_pr(comment_ok, [path], [], self.policy)
                self.assertTrue(res_ok["ok"], res_ok)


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
            env["PR_BODY"] = "## Proof\n\nRan `python3 -m unittest` -> 2 passed, 0 failed.\n"
            ok_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--repo",
                    str(repo),
                    "--base",
                    base_sha,
                    "--head",
                    head_sha,
                    "--pr-body-env",
                    "PR_BODY",
                    "--json",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr + ok_proc.stdout)
            payload = json.loads(ok_proc.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["changed_files"], ["src/a.py"])

            # Git rename of a test file to docs/archive.md must keep tests/test_old.py (--no-renames).
            subprocess.run(["git", "checkout", "-b", "rename-feat", base_sha], cwd=repo, check=True, capture_output=True)
            (repo / "docs").mkdir()
            subprocess.run(["git", "mv", "tests/test_old.py", "docs/archive.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "rename"], cwd=repo, check=True, capture_output=True)
            rename_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()
            ren_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--repo",
                    str(repo),
                    "--base",
                    base_sha,
                    "--head",
                    rename_sha,
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ren_proc.returncode, 1, ren_proc.stderr + ren_proc.stdout)
            self.assertIn("tests/test_old.py", ren_proc.stdout)

            # Ref injection rejected.
            bad_ref = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--repo",
                    str(repo),
                    "--base",
                    "--evil",
                    "--head",
                    head_sha,
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_ref.returncode, 2, bad_ref.stderr + bad_ref.stdout)

            # Empty PR body env var evaluates as missing Proof (exit 1); unset env var exits 2.
            empty_env = os.environ.copy()
            empty_env["PR_BODY"] = ""
            empty_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--repo",
                    str(repo),
                    "--base",
                    base_sha,
                    "--head",
                    head_sha,
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=empty_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(empty_proc.returncode, 1, empty_proc.stderr + empty_proc.stdout)
            self.assertIn("missing Proof section", empty_proc.stdout)

            unset_env = os.environ.copy()
            unset_env.pop("PR_BODY", None)
            unset_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--repo",
                    str(repo),
                    "--base",
                    base_sha,
                    "--head",
                    head_sha,
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=unset_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(unset_proc.returncode, 2, unset_proc.stderr + unset_proc.stdout)

            # Deleted verification/test file with spaces still triggers Verification Integrity.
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
                [
                    sys.executable,
                    str(SCRIPT),
                    "--policy",
                    str(POLICY_PATH),
                    "--diff-file",
                    str(del_file),
                    "--pr-body-env",
                    "PR_BODY",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(del_proc.returncode, 1, del_proc.stderr + del_proc.stdout)
            self.assertIn("tests/my test.py", del_proc.stdout)


if __name__ == "__main__":
    unittest.main()
