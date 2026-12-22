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

        # F-39: trailing period on filename and absolute multi-segment path pass.
        for ok_result in ("Saved report.json.", "Log: /tmp/build/output"):
            with self.subTest(ok_result=ok_result):
                body = make_body(base_payload(proof_commands=[{"command": "python3 run.py", "result": ok_result}]))
                self.assertTrue(MOD.evaluate_pr(body, ["src/util.py"], [], self.policy)["ok"])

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
            f"```pr-evidence extra\n{valid_json}\n```\n",
            make_body(valid_json) + "\n ```pr-evidence\n" + valid_json + "\n ```\n",
            make_body(valid_json) + "\n```pr-evidence extra\n" + valid_json + "\n```\n",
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

        # Linear-time fence extraction (both blank-line-separated valid and missing-blank-line invalid).
        evil_prefix = ("[" * 8000) + ("`" * 4000)
        t0 = time.monotonic()
        res_fast = MOD.evaluate_pr(evil_prefix + "\n\n" + make_body(valid_json), ["src/util.py"], [], self.policy)
        elapsed = time.monotonic() - t0
        self.assertTrue(res_fast["ok"], res_fast)
        self.assertLess(elapsed, 0.5, f"fence extraction too slow: {elapsed:.3f}s")

        t0_nb = time.monotonic()
        res_fast_nb = MOD.evaluate_pr(evil_prefix + "\n" + make_body(valid_json), ["src/util.py"], [], self.policy)
        elapsed_nb = time.monotonic() - t0_nb
        self.assertFalse(res_fast_nb["ok"], res_fast_nb)
        self.assertLess(elapsed_nb, 0.5, f"fence extraction (no blank line) too slow: {elapsed_nb:.3f}s")

        for bad_res in ("a" * 16000, "./" + "a" * 16000 + "@", "." * 16000 + ".json"):
            with self.subTest(bad_res_prefix=bad_res[:12]):
                t1 = time.monotonic()
                res_quad = MOD.evaluate_pr(
                    make_body(base_payload(proof_commands=[{"command": "python3 test.py", "result": bad_res}])),
                    ["src/util.py"],
                    [],
                    self.policy,
                )
                elapsed_res = time.monotonic() - t1
                self.assertFalse(res_quad["ok"], res_quad)
                self.assertLess(elapsed_res, 0.2, f"result validation too slow: {elapsed_res:.3f}s")

    def test_f30_html_block_boundaries_and_inline_comment(self) -> None:
        valid_json = json.dumps(base_payload(risk_gate="human-review-required"))
        standard_json = json.dumps(base_payload(risk_gate="standard"))

        # Inline `<!--` literal must NOT mask a following valid block or hide a duplicate block.
        inline_then_valid = make_body(valid_json, prefix="The parser recognizes `<!--` here.\n\n")
        self.assertTrue(MOD.evaluate_pr(inline_then_valid, [".github/CODEOWNERS"], [], self.policy)["ok"])

        dup_after_inline = (
            make_body(valid_json)
            + "\nThe parser recognizes `<!--` here.\n\n"
            + make_body(standard_json)
        )
        self.assertFalse(MOD.evaluate_pr(dup_after_inline, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # Column-0 HTML block types 1–5 mask wrapped pr-evidence fences across blank lines.
        masked_html_types_1_to_5 = [
            f"<pre>\n\n{make_body(valid_json)}</pre>\n",
            f"<script>\n\n{make_body(valid_json)}</script>\n",
            f"<![CDATA[\n\n{make_body(valid_json)}]]>\n",
            f"<!--\n\n{make_body(valid_json)}-->\n",
            f"<!DOCTYPE\nhtml\n\n{make_body(valid_json)}>\n",
            f"  <!--\n\n{make_body(valid_json)}-->\n",
        ]
        for body in masked_html_types_1_to_5:
            with self.subTest(masked_type15=body[:24]):
                self.assertFalse(MOD.evaluate_pr(body, ["src/util.py"], [], self.policy)["ok"])

        # A closed HTML comment followed by a blank line leaves the active evidence fence valid.
        comment_then_valid = f"<!--\n{make_body(standard_json)}-->\n\n{make_body(valid_json)}"
        self.assertTrue(MOD.evaluate_pr(comment_then_valid, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # Non-blank-preceded fences (including F-45, F-46, Type 6/7, nbsp, paragraphs) fail closed.
        no_blank_prefixes = [
            "<div>\n",
            "<div>\n\u00a0\n",
            "<span>\n",
            "<span/>\n",
            "<span hidden inert>\n",
            "hello\n01. # Review\n<span>\n",
            "1. hello\n2. # Review\n<span>\n",
            "> hello\n> ===\n<span>\n",
            "hello\n",
            "<details><summary>Proof</summary>\n",
            "hello\n    continuation\n<span>\n",
            "<!-- closed -->\n",
        ]
        for prefix in no_blank_prefixes:
            with self.subTest(no_blank_prefix=prefix[:28]):
                self.assertFalse(MOD.evaluate_pr(prefix + make_body(valid_json), [".github/CODEOWNERS"], [], self.policy)["ok"])
            with self.subTest(blank_isolated_prefix=prefix[:28]):
                # Adding an ASCII blank line guarantees top-level CodeBlock isolation in GFM.
                isolated_single = prefix + "\n" + make_body(valid_json)
                self.assertTrue(MOD.evaluate_pr(isolated_single, [".github/CODEOWNERS"], [], self.policy)["ok"], isolated_single)
                isolated_dup = isolated_single + "\n" + prefix + "\n" + make_body(standard_json)
                res_dup = MOD.evaluate_pr(isolated_dup, [".github/CODEOWNERS"], [], self.policy)
                self.assertFalse(res_dup["ok"], res_dup)
                self.assertTrue(any("duplicate" in e for e in res_dup["errors"]), res_dup)

        # Duplicate/non-exact info-string representations must fail standalone and as second blocks.
        for weird_info in (
            "pr&#45;evidence",
            "pr&#x2d;evidence",
            r"pr\-evidence",
            r"pr\&#45;evidence",
            "pr-evidence&#32;extra",
            "pr-evidence\x0cmore",
            "pr-evidence\x0bmore",
            "pr-evidence\u00a0more",
            "pr-evidence&#11;more",
            "pr-evidence&#xB;more",
            "pr-evidence&Tab;more",
            "pr-evidence&nbsp;more",
            "pr-evidence&NewLine;more",
            "pr&#45;evidence&#11;more",
        ):
            with self.subTest(weird_info=repr(weird_info)):
                standalone = f"```{weird_info}\n{valid_json}\n```\n"
                self.assertFalse(MOD.evaluate_pr(standalone, ["src/util.py"], [], self.policy)["ok"])
                appended = make_body(valid_json) + "\n" + standalone
                self.assertFalse(MOD.evaluate_pr(appended, ["src/util.py"], [], self.policy)["ok"])
                if weird_info in ("pr-evidence&#11;more", "pr-evidence&#xB;more"):
                    tilde_dup = make_body(valid_json) + f"\n~~~{weird_info}\n{{}}\n~~~\n"
                    self.assertFalse(MOD.evaluate_pr(tilde_dup, ["src/util.py"], [], self.policy)["ok"])

        # F-51 & F-53: Unicode case-folding near-misses must not open or close ASCII HTML blocks.
        for unicode_html_bad in (
            f"<d\u0130v>\n<!--\n\n{make_body(valid_json)}-->\n",
            f"<d\u0131v>\n<!--\n\n{make_body(valid_json)}-->\n",
            f"<\u017fection>\n<!--\n\n{make_body(valid_json)}-->\n",
            f"<pre>\n</\u017fcript>\n\n{make_body(valid_json)}</pre>\n",
        ):
            with self.subTest(unicode_html_bad=unicode_html_bad[:16]):
                self.assertFalse(MOD.evaluate_pr(unicode_html_bad, [".github/CODEOWNERS"], [], self.policy)["ok"])

        res_f53_dup = MOD.evaluate_pr(
            f"{make_body(valid_json)}\n<\u017fcript>\n\n{make_body('{}')}",
            [".github/CODEOWNERS"],
            [],
            self.policy,
        )
        self.assertFalse(res_f53_dup["ok"], res_f53_dup)
        self.assertTrue(any("duplicate" in e for e in res_f53_dup["errors"]), res_f53_dup)

        # F-54: oversized numeric character references in unrelated fences must not crash.
        for long_ref in ("&#" + ("9" * 5000) + ";", "&#x" + ("f" * 5000) + ";"):
            with self.subTest(long_ref_prefix=long_ref[:5]):
                long_body = f"```lang{long_ref}\nfoo\n```\n\n{make_body(valid_json)}"
                self.assertTrue(MOD.evaluate_pr(long_body, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # ASCII uppercase Type 6 control and Unicode non-Type-1 control pass cleanly.
        for unicode_ctrl_ok in (
            f"<DIV>\n~~~\n</DIV>\n\n{make_body(valid_json)}",
            f"<\u017fcript>\n\n{make_body(valid_json)}",
        ):
            with self.subTest(unicode_ctrl_ok=unicode_ctrl_ok[:12]):
                self.assertTrue(MOD.evaluate_pr(unicode_ctrl_ok, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # F-55: strip exactly one leading U+FEFF before block extraction (Pandoc parity).
        for bom_bad in (
            f"\ufeff<!--\n\n{make_body(valid_json)}-->\n",
            f"\ufeff<pre>\n\n{make_body(valid_json)}</pre>\n",
            f"\ufeff~~~\n\n{make_body(valid_json)}~~~\n",
            f"\ufeff````markdown\n\n{make_body(valid_json)}````\n",
            f"\ufeff<!--\r\n\r\n{make_body(valid_json).replace(chr(10), chr(13) + chr(10))}-->\r\n",
            f"\ufeff\ufeff{make_body(valid_json)}",
        ):
            with self.subTest(bom_bad=repr(bom_bad[:18])):
                self.assertFalse(MOD.evaluate_pr(bom_bad, [".github/CODEOWNERS"], [], self.policy)["ok"])

        for bom_ok in (
            f"\ufeff{make_body(valid_json)}",
            f"\ufeff<div>\n~~~\n</div>\n\n{make_body(valid_json)}",
            f"\ufeff\ufeff<!--\n\n{make_body(valid_json)}-->\n",
        ):
            with self.subTest(bom_ok=repr(bom_ok[:18])):
                self.assertTrue(MOD.evaluate_pr(bom_ok, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # Unclosed indented HTML/fence ambiguity and non-top-level openers fail closed.
        for ambig_body in (
            f"{make_body(valid_json)}\n- item\n\n  <!--\n\n{make_body(standard_json)}",
            f"{make_body(valid_json)}\n- item\n\n  ```markdown\n\n{make_body(standard_json)}",
            f"{make_body(valid_json)}\nhello\n    continuation\n<span>\n{make_body(standard_json)}",
            f"<div>\n~~~\n</div>\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"<span>\n~~~\n</span>\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"- item\n  ~~~\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"# Heading\n<span>\n~~~\n</span>\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"  <div>\n  ~~~\n  </div>\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"<pre>\nhi\n</pre>\n<div>\n~~~\n</div>\n\n<!--\n~~~\n\n{make_body(valid_json)}-->\n",
            f"- item\n\n  ```bash\n  echo hi\n  ```\n\n{make_body(valid_json)}",
        ):
            with self.subTest(ambig_body=ambig_body[:36]):
                self.assertFalse(MOD.evaluate_pr(ambig_body, [".github/CODEOWNERS"], [], self.policy)["ok"])

        # F-50: visible duplicate masked by ~~~ inside Type 6 raw HTML must fail as duplicate.
        f50_dup = f"{make_body(valid_json)}\n<div>\n~~~\n</div>\n\n{make_body('{}')}"
        res_f50 = MOD.evaluate_pr(f50_dup, [".github/CODEOWNERS"], [], self.policy)
        self.assertFalse(res_f50["ok"], res_f50)
        self.assertTrue(any("duplicate" in e for e in res_f50["errors"]), res_f50)

        # F-50 valid controls and top-level closed blocks pass.
        for ok_ctrl in (
            f"<div>\n~~~\n</div>\n\n{make_body(valid_json)}",
            f"<span>\n~~~\n</span>\n\n{make_body(valid_json)}",
            f"<div>\n<!--\n</div>\n\n{make_body(valid_json)}",
            f"<pre/>\n~~~\n</pre>\n\n{make_body(valid_json)}",
            f"- item\n\n```bash\necho hi\n```\n\n{make_body(valid_json)}",
            f"hello\n<!-- note -->\n\n{make_body(valid_json)}",
            f"    ~~~\n\n{make_body(valid_json)}",
        ):
            with self.subTest(ok_ctrl=ok_ctrl[:28]):
                self.assertTrue(MOD.evaluate_pr(ok_ctrl, [".github/CODEOWNERS"], [], self.policy)["ok"], ok_ctrl)

        # Linear-time Type 7 attribute scan and repeated container prefix markers must stay O(n).
        t_tag = time.monotonic()
        many_attrs = "<a " + ("b=1 " * 4000) + "!\n\n" + make_body(valid_json)
        self.assertTrue(MOD.evaluate_pr(many_attrs, [".github/CODEOWNERS"], [], self.policy)["ok"])
        self.assertLess(time.monotonic() - t_tag, 0.2)

        t_cont = time.monotonic()
        self.assertTrue(
            MOD.evaluate_pr(("- " * 8000) + "x\n\n" + make_body(valid_json), [".github/CODEOWNERS"], [], self.policy)["ok"]
        )
        self.assertLess(time.monotonic() - t_cont, 0.2)

    def test_f32_diff_git_mode_only_and_binary_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["PR_BODY"] = TEMPLATE_PATH.read_text(encoding="utf-8")

            # Mode-only change on a high-risk workflow file must keep its path and fail standard risk.
            mode_diff = Path(tmp) / "mode.diff"
            mode_diff.write_text(
                "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n"
                "old mode 100644\n"
                "new mode 100755\n",
                encoding="utf-8",
            )
            mode_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(mode_diff), "--pr-body-env", "PR_BODY", "--json"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(mode_proc.returncode, 1, mode_proc.stderr + mode_proc.stdout)
            mode_json = json.loads(mode_proc.stdout)
            self.assertEqual(mode_json["changed_files"], [".github/workflows/ci.yml"])
            self.assertEqual(mode_json["risk_tier"], "high-risk-human-gate")

            # Binary image with spaces requires ui_evidence and passes once provided.
            img_diff = Path(tmp) / "img.diff"
            img_diff.write_text(
                "diff --git a/site/my image.png b/site/my image.png\n"
                "new file mode 100644\n"
                "index 0000000..1111111\n"
                "Binary files /dev/null and b/site/my image.png differ\n",
                encoding="utf-8",
            )
            img_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(img_diff), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(img_fail.returncode, 1, img_fail.stderr + img_fail.stdout)
            env_ui = os.environ.copy()
            env_ui["PR_BODY"] = make_body(
                base_payload(ui_evidence={"status": "verified", "summary": "Inspected updated site/my image.png in browser"})
            )
            img_ok = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(img_diff), "--pr-body-env", "PR_BODY"],
                env=env_ui,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(img_ok.returncode, 0, img_ok.stderr + img_ok.stdout)

            # Binary diff on a weakening-covered source file must be rejected as uninspected.
            bin_src = Path(tmp) / "bin_src.diff"
            bin_src.write_text(
                "diff --git a/tests/test_app.py b/tests/test_app.py\n"
                "index 1111111..2222222 100644\n"
                "Binary files a/tests/test_app.py and b/tests/test_app.py differ\n",
                encoding="utf-8",
            )
            env_neg = os.environ.copy()
            env_neg["PR_BODY"] = make_body(base_payload(negative_control=neg_ctrl()))
            bin_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(bin_src), "--pr-body-env", "PR_BODY"],
                env=env_neg,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bin_fail.returncode, 1, bin_fail.stderr + bin_fail.stdout)
            self.assertIn("uninspected binary diff", bin_fail.stdout)

            # F-37: quoted binary rename to a weakening-covered Python file must fail.
            ren_bin = Path(tmp) / "ren_bin.diff"
            ren_bin.write_text(
                'diff --git a/old.bin "b/src/\\303\\251.py"\n'
                "rename from old.bin\n"
                'rename to "src/\\303\\251.py"\n'
                'Binary files a/old.bin and "b/src/\\303\\251.py" differ\n',
                encoding="utf-8",
            )
            ren_bin_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(ren_bin), "--pr-body-env", "PR_BODY"],
                env=env_neg,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ren_bin_fail.returncode, 1, ren_bin_fail.stderr + ren_bin_fail.stdout)
            self.assertIn("uninspected binary diff", ren_bin_fail.stdout)

            # F-38: --no-prefix binary and mode-only headers keep paths; unparseable headers exit 2.
            np_bin = Path(tmp) / "np_bin.diff"
            np_bin.write_text(
                "diff --git tools/scripts/check-pr-evidence.py tools/scripts/check-pr-evidence.py\n"
                "index 1111111..2222222 100644\n"
                "Binary files tools/scripts/check-pr-evidence.py and tools/scripts/check-pr-evidence.py differ\n",
                encoding="utf-8",
            )
            np_bin_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(np_bin), "--pr-body-env", "PR_BODY", "--json"],
                env=env_neg,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(np_bin_fail.returncode, 1, np_bin_fail.stderr + np_bin_fail.stdout)
            np_bin_json = json.loads(np_bin_fail.stdout)
            self.assertEqual(np_bin_json["risk_tier"], "high-risk-human-gate")
            self.assertTrue(any("uninspected binary diff" in e for e in np_bin_json["errors"]), np_bin_json)

            np_mode = Path(tmp) / "np_mode.diff"
            np_mode.write_text(
                "diff --git .github/workflows/ci.yml .github/workflows/ci.yml\n"
                "old mode 100644\n"
                "new mode 100755\n",
                encoding="utf-8",
            )
            np_mode_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(np_mode), "--pr-body-env", "PR_BODY", "--json"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(np_mode_fail.returncode, 1, np_mode_fail.stderr + np_mode_fail.stdout)
            self.assertEqual(json.loads(np_mode_fail.stdout)["risk_tier"], "high-risk-human-gate")

            bad_hdr = Path(tmp) / "bad_hdr.diff"
            bad_hdr.write_text("diff --git foo.py bar.py\n", encoding="utf-8")
            bad_hdr_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(bad_hdr), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_hdr_proc.returncode, 2, bad_hdr_proc.stderr + bad_hdr_proc.stdout)

            # F-38: repeated, mismatched, and incomplete binary headers must exit 2.
            for label, bad_text in (
                (
                    "repeated",
                    "diff --git a/image.png b/image.png\n"
                    "Binary files a/image.png and b/image.png differ\n"
                    "Binary files a/src/run.py and b/src/run.py differ\n",
                ),
                (
                    "mismatched",
                    "diff --git a/image.png b/image.png\n"
                    "Binary files a/src/run.py and b/src/run.py differ\n",
                ),
                (
                    "incomplete",
                    "diff --git a/docs/readme.md b/\n"
                    "GIT binary patch\n",
                ),
                (
                    "and_in_path_mismatch",
                    "diff --git a/image.png b/image.png\n"
                    "Binary files a/src/a and b.py and b/src/a and b.py differ\n",
                ),
                (
                    "empty_sides",
                    "diff --git a/image.png b/image.png\n"
                    "Binary files a/ and b/ differ\n",
                ),
                (
                    "reversed_sides",
                    "diff --git a/old.bin b/new.bin\n"
                    "Binary files b/new.bin and a/old.bin differ\n",
                ),
                (
                    "conflicting_headers",
                    "diff --git a/src/run.py b/src/run.py\n"
                    "--- a/logo.png\n"
                    "+++ b/logo.png\n"
                    "Binary files a/src/run.py and b/src/run.py differ\n",
                ),
                (
                    "empty_norm_dot",
                    "diff --git a/./ b/./\n"
                    "Binary files a/./ and b/./ differ\n",
                ),
                (
                    "empty_norm_slash",
                    "diff --git a// b//\n"
                    "Binary files a// and b// differ\n",
                ),
                (
                    "rename_binary_devnull",
                    "diff --git a/old.bin b/src/run.py\n"
                    "rename from old.bin\n"
                    "rename to src/run.py\n"
                    "Binary files a/old.bin and /dev/null differ\n",
                ),
                (
                    "diff_paths_binary_devnull",
                    "diff --git a/old.bin b/src/run.py\n"
                    "Binary files a/old.bin and /dev/null differ\n",
                ),
                (
                    "empty_norm_text_dest",
                    "diff --git a/src/run.py b/src/run.py\n"
                    "--- a/src/run.py\n"
                    "+++ b/./\n"
                    "@@ -0,0 +1 @@\n"
                    "+pytest.skip()\n",
                ),
                (
                    "added_line_on_devnull",
                    "diff --git a/src/run.py b/src/run.py\n"
                    "--- a/src/run.py\n"
                    "+++ /dev/null\n"
                    "@@ -0,0 +1 @@\n"
                    "+pytest.skip()\n",
                ),
                (
                    "mixed_prefixless_rename",
                    "diff --git a/LICENSE b/LICENSE\n"
                    "rename from a/LICENSE\n"
                    "rename to LICENSE\n",
                ),
            ):
                with self.subTest(binary_case=label):
                    bf = Path(tmp) / f"bin_{label}.diff"
                    bf.write_text(bad_text, encoding="utf-8")
                    bp = subprocess.run(
                        [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(bf), "--pr-body-env", "PR_BODY"],
                        env=env,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(bp.returncode, 2, bp.stderr + bp.stdout)

            # Valid --no-prefix binary diff for literal `a/logo.png` passes standard PR template.
            np_lit = Path(tmp) / "np_lit.diff"
            np_lit.write_text(
                "diff --git a/logo.png a/logo.png\n"
                "Binary files a/logo.png and a/logo.png differ\n",
                encoding="utf-8",
            )
            np_lit_ok = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(np_lit), "--pr-body-env", "PR_BODY"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(np_lit_ok.returncode, 0, np_lit_ok.stderr + np_lit_ok.stdout)

            # F-48: valid prefixless 100% rename disambiguates a/LICENSE -> b/LICENSE with no stale LICENSE.
            p0_ren = Path(tmp) / "p0_ren.diff"
            p0_ren.write_text(
                "diff --git a/LICENSE b/LICENSE\n"
                "similarity index 100%\n"
                "rename from a/LICENSE\n"
                "rename to b/LICENSE\n",
                encoding="utf-8",
            )
            p0_ren_ok = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(p0_ren), "--pr-body-env", "PR_BODY", "--json"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p0_ren_ok.returncode, 0, p0_ren_ok.stderr + p0_ren_ok.stdout)
            self.assertEqual(json.loads(p0_ren_ok.stdout)["changed_files"], ["a/LICENSE", "b/LICENSE"])

            # F-48: valid prefixless rename with edit still scans weakening patterns on b/src/run.py.
            p0_edit = Path(tmp) / "p0_edit.diff"
            p0_edit.write_text(
                "diff --git a/LICENSE b/src/run.py\n"
                "similarity index 80%\n"
                "rename from a/LICENSE\n"
                "rename to b/src/run.py\n"
                "--- a/LICENSE\n"
                "+++ b/src/run.py\n"
                "@@ -1 +1 @@\n"
                "-x\n"
                "+pytest.skip()\n",
                encoding="utf-8",
            )
            p0_edit_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(p0_edit), "--pr-body-env", "PR_BODY"],
                env=env_neg,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p0_edit_fail.returncode, 1, p0_edit_fail.stderr + p0_edit_fail.stdout)
            self.assertIn("py-test-skip", p0_edit_fail.stdout)

            # Valid prefixed binary diff for `src/a and b.py` is caught as uninspected binary diff (exit 1).
            and_bin = Path(tmp) / "and_bin.diff"
            and_bin.write_text(
                "diff --git a/src/a and b.py b/src/a and b.py\n"
                "Binary files a/src/a and b.py and b/src/a and b.py differ\n",
                encoding="utf-8",
            )
            and_bin_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(and_bin), "--pr-body-env", "PR_BODY"],
                env=env_neg,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(and_bin_fail.returncode, 1, and_bin_fail.stderr + and_bin_fail.stdout)
            self.assertIn("uninspected binary diff", and_bin_fail.stdout)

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
            (base_payload(proof_commands=[{"command": "pytest", "result": "Log saved: ./??"}]), ["src/util.py"]),
            (base_payload(proof_commands=[{"command": "pytest", "result": "Saved ..json"}]), ["src/util.py"]),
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
    def test_cli_keeps_a_contributor_file_name_on_its_line(self) -> None:
        name = r"tools/a\n::error::forged\033[2K\302\2332K\342\200\215.test.ts"
        with tempfile.TemporaryDirectory() as tmp:
            diff, body = Path(tmp) / "x.diff", Path(tmp) / "body.md"
            diff.write_text(
                f'diff --git "a/{name}" "b/{name}"\nnew file mode 100644\n--- /dev/null\n+++ "b/{name}"\n'
                '@@ -0,0 +1 @@\n+test.skip("x", () => {});\n', encoding="utf-8")
            body.write_text(make_body(base_payload()), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--diff-file", str(diff), "--pr-body-file", str(body)],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn(r"tools/a\u000a::error::forged\u001b[2K\u009b2K" + "\u200d.test.ts", proc.stdout)
        for line in proc.stdout.rstrip("\n").split("\n"):
            self.assertTrue(line.startswith(("pr-evidence FAIL", "ERROR: ")), line)
            self.assertTrue(line.replace("\u200d", "").isprintable(), repr(line))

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

            # F-31: .gitattributes `-diff` on a weakening-covered test file must NOT hide pytest.skip.
            subprocess.run(["git", "checkout", "-b", "attr-feat", base_sha], cwd=repo, check=True, capture_output=True)
            (repo / ".gitattributes").write_text("tests/test_skip.py -diff\n", encoding="utf-8")
            (repo / "tests" / "test_skip.py").write_text("import pytest\npytest.skip('later')\n", encoding="utf-8")
            subprocess.run(["git", "add", ".gitattributes", "tests/test_skip.py"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "attr skip"], cwd=repo, check=True, capture_output=True)
            attr_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()
            env_attr = os.environ.copy()
            env_attr["PR_BODY"] = make_body(base_payload(negative_control=neg_ctrl()))
            attr_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", attr_sha, "--pr-body-env", "PR_BODY"],
                env=env_attr,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(attr_proc.returncode, 1, attr_proc.stderr + attr_proc.stdout)
            self.assertIn("py-test-skip", attr_proc.stdout)

            # F-31: real binary PNG asset must NOT trigger UTF-8 decode failure under --base/--head.
            subprocess.run(["git", "checkout", "-b", "png-feat", base_sha], cwd=repo, check=True, capture_output=True)
            (repo / "site").mkdir()
            (repo / "site" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe\x00\x01")
            subprocess.run(["git", "add", "site/logo.png"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "binary png"], cwd=repo, check=True, capture_output=True)
            png_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()
            env_png = os.environ.copy()
            env_png["PR_BODY"] = make_body(
                base_payload(ui_evidence={"status": "verified", "summary": "Inspected updated site/logo.png in browser"})
            )
            png_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", png_sha, "--pr-body-env", "PR_BODY"],
                env=env_png,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(png_proc.returncode, 0, png_proc.stderr + png_proc.stdout)

            # F-35: valid POSIX filenames with leading space or backslash must still be inspected.
            subprocess.run(["git", "checkout", "-b", "odd-names", base_sha], cwd=repo, check=True, capture_output=True)
            (repo / " leading.py").write_text("import pytest\npytest.skip('lead')\n", encoding="utf-8")
            (repo / "tests" / "a\\b.py").write_text("import pytest\npytest.skip('slash')\n", encoding="utf-8")
            subprocess.run(["git", "add", " leading.py", "tests/a\\b.py"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "odd names"], cwd=repo, check=True, capture_output=True)
            odd_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
            ).stdout.strip()
            odd_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--policy", str(POLICY_PATH), "--repo", str(repo), "--base", base_sha, "--head", odd_sha, "--pr-body-env", "PR_BODY", "--json"],
                env=env_attr,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(odd_proc.returncode, 1, odd_proc.stderr + odd_proc.stdout)
            odd_json = json.loads(odd_proc.stdout)
            self.assertEqual(len(odd_json["unacknowledged_weakening"]), 2, odd_json)


if __name__ == "__main__":
    unittest.main()
