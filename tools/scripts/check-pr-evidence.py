#!/usr/bin/env python3
"""Deterministic PR evidence, risk-tier, and verification-integrity guard.

Python 3.11+, standard library only. Single-file portable script.

Checks:
  1. Substantive Proof section (ignores fenced code blocks when locating headings,
     strips HTML comments and unchecked checkboxes, rejects placeholders and prose
     without concrete proof tokens).
  2. UI and motion evidence requirements (ignores negated disclaimers; static
     screenshots alone do not satisfy motion).
  3. Verification-integrity acknowledgment + negative control whenever verification,
     test, CI, policy, or hook paths change, plus detection of weakening patterns in
     added lines requiring explicit finding-ID citation and negative control.
  4. Server-side high-risk surface classification (`high-risk-human-gate` vs `standard`)
     requiring explicit non-negated human-review acknowledgment and rejecting
     low/standard-risk or auto-merge claims on stripped PR text.

Exit codes:
  0: all checks passed
  1: one or more evidence/integrity checks failed
  2: usage, policy, input, or git error
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

REQUIRED_POLICY_SCHEMA = "pr-risk-policy-1"
DOC_SUFFIXES = frozenset({".md", ".txt"})
SAFE_REF_RE = re.compile(r"^[A-Za-z0-9._/@^{}~:-]+$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
UNCHECKED_BOX_RE = re.compile(r"^\s*[-*+]\s+\[\s\]\s.*$", re.MULTILINE)
CHECKED_BOX_PREFIX_RE = re.compile(r"^\s*[-*+]\s+\[[xX]\]\s*", re.MULTILINE)
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+([^\r\n]+?)[ \t]*$", re.MULTILINE)
INLINE_PROOF_RE = re.compile(
    r"^[ \t]*(?:\*\*|__)?(proof|verification|testing|evidence)(?:\*\*|__)?[ \t]*:[ \t]*(?:\*\*|__)?[ \t]*([^\r\n]*)$",
    re.IGNORECASE | re.MULTILINE,
)
INLINE_INTEGRITY_RE = re.compile(
    r"^[ \t]*(?:\*\*|__)?(verification\s+integrity(?:\s*&\s*risk)?|negative\s+control)(?:\*\*|__)?[ \t]*:[ \t]*(?:\*\*|__)?[ \t]*([^\r\n]*)$",
    re.IGNORECASE | re.MULTILINE,
)
PROOF_HEADING_NAMES = frozenset({"proof", "verification", "testing", "evidence"})
INTEGRITY_HEADING_NAMES = frozenset(
    {
        "verification integrity",
        "verification integrity & risk",
        "verification integrity and risk",
        "negative control",
    }
)
PLACEHOLDER_PHRASES = frozenset(
    {
        "tbd",
        "todo",
        "tba",
        "n/a",
        "na",
        "none",
        "tests pass",
        "all tests pass",
        "checks pass",
        "ci pass",
        "ci passes",
        "lgtm",
        "looks good",
        "it works",
        "works",
        "works for me",
        "verified",
        "done",
        "pass",
        "passed",
    }
)
CONCRETE_PROOF_RE = re.compile(
    r"`[^`\n]+`"
    r"|https?://\S+"
    r"|!\[[^\]]*\]\([^)]+\)"
    r"|\b\d+\s+(?:pass(?:ed|ing)?|fail(?:ed|ing)?|tests?|checks?|assertions?|errors?|warnings?|ok)\b"
    r"|\b0\s+fail(?:s|ed|ures?)?\b"
    r"|\bexit(?:\s+code)?\s+0\b"
    r"|\b(?:PASS|OK)\b"
    r"|(?:\./|~/)[A-Za-z0-9._/-]+"
    r"|(?:[A-Za-z0-9._-]+/){2,}[A-Za-z0-9._-]+"
    r"|[A-Za-z0-9._/-]+\.(?:log|png|jpe?g|webp|gif|mp4|webm|mov|json|txt|py|ts|tsx|js|sh)\b"
)
_NEGATED_UI_RE = re.compile(
    r"\b(?:no|not|without|didn't|did not|never|skip(?:ped)?|unable to|missing)\s+(?:[a-z]+\s+){0,2}"
    r"(?:screenshots?|captures?|browser|viewports?|renders?|rendered|simulators?|maestro|playwright|agent-browser)\b",
    re.IGNORECASE,
)
_NEGATED_MOTION_RE = re.compile(
    r"\b(?:no|not|without|didn't|did not|never|skip(?:ped)?|unable to|missing)\s+(?:[a-z]+\s+){0,2}"
    r"(?:videos?|recordings?|frames?|fps|ffmpeg|playback|motion checks?|screen recordings?)\b",
    re.IGNORECASE,
)
_NEGATED_RISK_RE = re.compile(
    r"\b(?:(?:no|not|without|never)[ \t]+(?!(?:skip(?:ped)?|waive[sd]?)\b)(?:[a-z]+[ \t]+){0,2}"
    r"|(?<!do not )(?<!don't )(?<!never )(?<!not )(?:skip(?:ped)?|waive[sd]?)[ \t]+(?:[a-z]+[ \t]+){0,2})"
    r"(?:human[\s-]review|codeowners|owner[\s-]review|high[\s-]risk|human[\s-]gate|manual[\s-]merge)\b",
    re.IGNORECASE,
)
_DENIED_RISK_RE = re.compile(
    r"\b(?:"
    r"(?:no|without|not[ \t]+requiring?)[ \t]+(?:[a-z]+[ \t]+){0,2}(?:human[\s-]review|codeowners|owner[\s-]review|human[\s-]gate)"
    r"|(?<!do not )(?<!don't )(?<!never )(?<!not )(?:skip(?:ped)?|waive[sd]?)[ \t]+(?:[a-z]+[ \t]+){0,2}(?:human[\s-]review|codeowners|owner[\s-]review|human[\s-]gate)"
    r"|(?:human[\s-]review|codeowners|owner[\s-]review|human[\s-]gate)(?:[ \t]*[:=][ \t]*|[ \t]+(?:(?:is|was|were|are)[ \t]+)?)(?:not[ \t]+(?:required|needed)|unnecessary|waived|skipped|none|no|false|n/?a)"
    r"|not[ \t]+high[\s-]risk"
    r")\b",
    re.IGNORECASE,
)
_NEGATED_CONTROL_RE = re.compile(
    r"(?<![a-z0-9_-])(?:no|not|without|didn't|did not|never|skip(?:ped)?|unable to|missing|absent|none)[ \t]+(?:[a-z]+[ \t]+){0,3}"
    r"(?:negative[\s-]controls?|planted[\s-](?:failure|regression|violation)|still fails?|failed before|fails? on broken)\b"
    r"|\b(?:negative[\s-]controls?|planted[\s-](?:failure|regression|violation))(?:[ \t]*[:=][ \t]*|[ \t]+(?:(?:is|was|were|are)[ \t]+)?)"
    r"(?:none|n/?a|missing|absent|no|false|not[ \t]+(?:run|performed|executed|tested|added|needed|applicable)|skipped|omitted)\b",
    re.IGNORECASE,
)
UI_EVIDENCE_RE = re.compile(
    r"\b(?:screenshots?|captures?|browser|viewports?|renders?|rendered|simulators?|maestro|playwright|agent-browser|no visual change)\b",
    re.IGNORECASE,
)
MOTION_EVIDENCE_RE = re.compile(
    r"\b(?:videos?|recordings?|frames?|fps|ffmpeg|playback|motion check|screen recording|no motion change)\b",
    re.IGNORECASE,
)
_NEGATIVE_CONTROL_CORE = (
    r"(?:negative[\s-]controls?|planted[\s-](?:failure|regression|violation)|still fails?|failed before|fails? on broken)"
)
WEAKENING_CONTROL_RE = re.compile(rf"\b{_NEGATIVE_CONTROL_CORE}\b", re.IGNORECASE)
VERIFICATION_JUSTIFICATION_RE = re.compile(
    rf"\b(?:{_NEGATIVE_CONTROL_CORE}|justification|rationale)\b", re.IGNORECASE
)
RISK_ACK_RE = re.compile(
    r"\b(?:human[\s-]review|codeowners|owner[\s-]review|high[\s-]risk|human[\s-]gate|manual[\s-]merge|do not auto[\s-]?merge)\b",
    re.IGNORECASE,
)
UNSAFE_AUTOMERGE_RE = re.compile(
    r"(?<!not )(?<!no )(?<!never )(?<!don't )(?<!do not )\b(?:"
    r"auto[\s-]?merge\s+(?:approved|enabled|ok|ready|safe|allowed)"
    r"|auto[\s-]?merge\s*:\s*true"
    r"|safe\s+to\s+auto[\s-]?merge"
    r"|eligible\s+for\s+auto[\s-]?merge"
    r"|can\s+auto[\s-]?merge"
    r")\b"
    r"|\brisk(?:\s+tier)?\s*[:=]\s*`?(?:low|standard)`?\b"
    r"|\blow[\s-]risk\s+change\b"
    r"|-\s*\[[xX]\]\s*`?standard`?\b",
    re.IGNORECASE,
)
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass(frozen=True)
class WeakeningRule:
    id: str
    regex: re.Pattern[str]
    paths: tuple[str, ...]


@dataclass(frozen=True)
class Policy:
    high_risk_paths: tuple[str, ...]
    verification_paths: tuple[str, ...]
    ui_paths: tuple[str, ...]
    motion_paths: tuple[str, ...]
    weakening_rules: tuple[WeakeningRule, ...]


def normalize_posix_path(raw: str) -> str:
    """Normalize a repository-relative POSIX path without dropping internal segments."""
    p = raw.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _glob_segment_to_regex(segment: str) -> str:
    out: list[str] = []
    for ch in segment:
        if ch == "*":
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(ch))
    return "".join(out)


def _collapse_doublestar(parts: list[str]) -> list[str]:
    collapsed: list[str] = []
    for part in parts:
        if part == "**" and collapsed and collapsed[-1] == "**":
            continue
        collapsed.append(part)
    return collapsed


def glob_to_regex(pattern: str, *, ignore_case: bool = False) -> re.Pattern[str]:
    """Compile a POSIX glob pattern supporting ** (zero or more segments), *, and ?.

    Avoids Python 3.13's Path.full_match and uses [^/]+/ for ** to prevent cross-slash
    backtracking across multiple ** segments.
    """
    flags = re.IGNORECASE if ignore_case else 0
    norm = normalize_posix_path(pattern)
    if not norm:
        return re.compile(r"^$", flags)
    parts = _collapse_doublestar(norm.split("/"))
    regex_parts: list[str] = []
    last = len(parts) - 1
    for i, part in enumerate(parts):
        if part == "**":
            if i == 0 and i == last:
                regex_parts.append(".*")
            elif i == 0:
                regex_parts.append("(?:[^/]+/)*")
            elif i == last:
                regex_parts.append("(?:/.*)?")
            else:
                regex_parts.append("/(?:[^/]+/)*")
        else:
            if regex_parts and parts[i - 1] != "**":
                regex_parts.append("/")
            regex_parts.append(_glob_segment_to_regex(part))
    return re.compile("^" + "".join(regex_parts) + "$", flags)


def match_glob(path: str, pattern: str, *, ignore_case: bool = False) -> bool:
    """Return True if repo-relative POSIX path matches pattern."""
    return glob_to_regex(pattern, ignore_case=ignore_case).match(normalize_posix_path(path)) is not None


def matches_any(path: str, patterns: tuple[str, ...] | list[str], *, ignore_case: bool = True) -> bool:
    norm = normalize_posix_path(path)
    return any(match_glob(norm, pat, ignore_case=ignore_case) for pat in patterns)


def _is_doc_file(path: str) -> bool:
    return Path(path).suffix.lower() in DOC_SUFFIXES


def _split_lf_keepends(text: str) -> list[str]:
    """Split strictly on LF (never form-feed or Unicode separators), preserving line endings."""
    if not text:
        return []
    parts = text.split("\n")
    lines = [part + "\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def _collapse_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_lf_lines(text: str) -> list[str]:
    """Split strictly on LF so bare CR, form-feed, and Unicode separators stay inside hunk lines."""
    if not text:
        return []
    parts = text.split("\n")
    return parts[:-1] if text.endswith("\n") else parts


def _mask_comment_line(stripped: str, in_comment: bool) -> tuple[str, bool]:
    """Mask HTML comment spans within a single line while preserving exact length."""
    chars: list[str] = []
    i = 0
    n = len(stripped)
    while i < n:
        if in_comment:
            end = stripped.find("-->", i)
            if end == -1:
                chars.append(" " * (n - i))
                return "".join(chars), True
            chars.append(" " * (end + 3 - i))
            i = end + 3
            in_comment = False
        else:
            start = stripped.find("<!--", i)
            if start == -1:
                chars.append(stripped[i:])
                break
            chars.append(stripped[i:start])
            chars.append("    ")
            i = start + 4
            in_comment = True
    return "".join(chars), in_comment


def _mask_markdown(text: str) -> tuple[str, str]:
    """Return (no_comments, no_comments_no_fences) with exact offsets in one document-order pass."""
    no_comments: list[str] = []
    no_fences: list[str] = []
    in_fence: str | None = None
    in_comment = False
    for line in _split_lf_keepends(text):
        stripped = line.rstrip("\r\n")
        eol = line[len(stripped) :]
        if in_fence is not None:
            no_comments.append(line)
            no_fences.append(" " * len(stripped) + eol)
            close_re = rf"^[ \t]*{re.escape(in_fence[0])}{{{len(in_fence)},}}[ \t]*$"
            if re.match(close_re, stripped):
                in_fence = None
            continue
        if not in_comment:
            fence_m = FENCE_RE.match(stripped)
            if fence_m:
                in_fence = fence_m.group(1)
                no_comments.append(line)
                no_fences.append(" " * len(stripped) + eol)
                continue
        masked_line, in_comment = _mask_comment_line(stripped, in_comment)
        masked_full = masked_line + eol
        no_comments.append(masked_full)
        no_fences.append(masked_full)
    return "".join(no_comments), "".join(no_fences)


def _clean_text_for_length(text: str) -> str:
    cleaned = CHECKED_BOX_PREFIX_RE.sub("", text)
    cleaned = re.sub(r"^\s*[-*+]\s+", "", cleaned, flags=re.MULTILINE)
    return _collapse_ws(cleaned)


def _normalize_phrase(text: str) -> str:
    return re.sub(r"[^a-z0-9/ ]+", "", text.lower()).strip()


def _is_substantive_text(text: str, min_chars: int = 20) -> tuple[bool, str]:
    cleaned = _clean_text_for_length(text)
    if not cleaned:
        return False, "section is empty after removing HTML comments and unchecked boxes"
    if _normalize_phrase(cleaned) in PLACEHOLDER_PHRASES:
        return False, f"section contains placeholder text only ({cleaned!r})"
    if len(cleaned) < min_chars:
        return False, f"section is too short ({len(cleaned)} chars, need >= {min_chars})"
    return True, cleaned


def _extract_heading_section(no_comments: str, no_fences: str, names: frozenset[str]) -> str | None:
    headings = list(HEADING_RE.finditer(no_fences))
    for idx, match in enumerate(headings):
        level = len(match.group(1))
        title = re.sub(r"\s+", " ", match.group(2).strip().lower()).rstrip(":")
        if title in names:
            start = match.end()
            end = len(no_comments)
            for nxt in headings[idx + 1 :]:
                if len(nxt.group(1)) <= level:
                    end = nxt.start()
                    break
            return no_comments[start:end]
    return None


def _normalize_prose(text: str) -> str:
    """Strip inline Markdown emphasis, links, simple HTML tags, and collapse whitespace."""
    out = re.sub(r"(?<!!)\[([^\]]+)\]\([^)]*\)", r"\1", text)
    out = re.sub(r"</?(?:b|strong|i|em|code|span|u|mark)\b[^>]*>", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\\([*_`:\-])", r"\1", out)
    out = re.sub(r"\*\*|__|(?<!`)`(?!`)", "", out)
    out = re.sub(r"(?<!\w)[*_]+|[*_]+(?!\w)", "", out)
    return _collapse_ws(out)


def _extract_inline_section(no_comments: str, no_fences: str, inline_re: re.Pattern[str]) -> str:
    match = inline_re.search(no_fences)
    if not match:
        return ""
    nc_lines = _split_lf_lines(no_comments)
    nf_lines = _split_lf_lines(no_fences)
    start_idx = no_fences[: match.start()].count("\n")
    label_end_col = match.start(2) - match.start(0)
    collected = [nc_lines[start_idx][label_end_col:]]
    for idx in range(start_idx + 1, len(nc_lines)):
        if nc_lines[idx].strip() == "":
            break
        nf_line = nf_lines[idx]
        if HEADING_RE.match(nf_line) or INLINE_PROOF_RE.match(nf_line) or INLINE_INTEGRITY_RE.match(nf_line):
            break
        collected.append(nc_lines[idx])
    return UNCHECKED_BOX_RE.sub("", "\n".join(collected)).strip()


def extract_section(no_comments: str, no_fences: str, names: frozenset[str], inline_re: re.Pattern[str]) -> str:
    """Extract a named markdown section (or matching inline label) from pre-masked views."""
    raw = _extract_heading_section(no_comments, no_fences, names)
    if raw is not None:
        return UNCHECKED_BOX_RE.sub("", raw).strip()
    return _extract_inline_section(no_comments, no_fences, inline_re)


def _strip_diff_prefix(raw_path: str, prefix: str) -> str:
    path = raw_path.split("\t", 1)[0].strip()
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        path = path[1:-1]
    if path == "/dev/null":
        return ""
    if path.startswith(prefix):
        path = path[len(prefix) :]
    return normalize_posix_path(path)


def parse_unified_diff(diff_text: str) -> tuple[list[str], list[tuple[str, int, str]]]:
    """Parse unified diff into (changed_files, added_lines[(path, new_line_no, content)]).

    Tracks hunk remaining old/new line counts so added content lines starting with header
    prefixes (e.g. `+++ `, `--- `, `diff --git `) cannot spoof headers or escape hunks.
    """
    changed_files: list[str] = []
    seen_files: set[str] = set()
    added_lines: list[tuple[str, int, str]] = []
    current_file: str | None = None
    old_file: str | None = None
    new_line_no = 0
    rem_old = 0
    rem_new = 0

    def _record_file(path: str) -> None:
        if path and path not in seen_files:
            seen_files.add(path)
            changed_files.append(path)

    for line in _split_lf_lines(diff_text):
        if rem_old > 0 or rem_new > 0:
            if line.startswith("+"):
                if current_file is not None:
                    added_lines.append((current_file, new_line_no, line[1:]))
                new_line_no += 1
                rem_new = max(0, rem_new - 1)
            elif line.startswith("-"):
                rem_old = max(0, rem_old - 1)
            elif line.startswith(" "):
                new_line_no += 1
                rem_old = max(0, rem_old - 1)
                rem_new = max(0, rem_new - 1)
            # Lines like "\ No newline at end of file" leave counters unchanged.
            continue

        hdr = line.rstrip("\r")
        if hdr.startswith("diff --git "):
            current_file = None
            old_file = None
        elif hdr.startswith("rename from "):
            old_file = normalize_posix_path(hdr[len("rename from ") :])
            _record_file(old_file)
        elif hdr.startswith("rename to "):
            current_file = normalize_posix_path(hdr[len("rename to ") :])
            _record_file(current_file)
        elif hdr.startswith("--- "):
            old_file = _strip_diff_prefix(hdr[4:], "a/") or None
            if old_file:
                _record_file(old_file)
        elif hdr.startswith("+++ "):
            new_path = _strip_diff_prefix(hdr[4:], "b/")
            current_file = new_path or None
            if new_path:
                _record_file(new_path)
            elif old_file:
                _record_file(old_file)
        elif hdr.startswith("@@ "):
            hunk_m = HUNK_RE.match(hdr)
            if hunk_m:
                rem_old = int(hunk_m.group(2)) if hunk_m.group(2) is not None else 1
                new_line_no = int(hunk_m.group(3))
                rem_new = int(hunk_m.group(4)) if hunk_m.group(4) is not None else 1
    return changed_files, added_lines


def validate_git_ref(ref: str) -> str:
    """Reject flags, whitespace, control characters, and range operators in git refs."""
    if not ref or ref.startswith("-") or ".." in ref or ref.endswith("/") or not SAFE_REF_RE.fullmatch(ref):
        raise ValueError(f"invalid git ref: {ref!r}")
    return ref


def load_policy(policy_path: Path) -> Policy:
    if not policy_path.is_file():
        raise ValueError(f"policy file not found: {policy_path}")
    data = json.loads(policy_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != REQUIRED_POLICY_SCHEMA:
        raise ValueError(f"policy schema must be {REQUIRED_POLICY_SCHEMA!r}")
    for key in ("high_risk_paths", "verification_paths", "ui_paths", "motion_paths", "weakening_patterns"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"policy key {key!r} must be a list")
    rules: list[WeakeningRule] = []
    for entry in data["weakening_patterns"]:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("id"), str)
            or not isinstance(entry.get("regex"), str)
            or not isinstance(entry.get("paths"), list)
        ):
            raise ValueError(f"invalid weakening_patterns entry: {entry!r}")
        rules.append(
            WeakeningRule(
                id=entry["id"],
                regex=re.compile(entry["regex"]),
                paths=tuple(str(p) for p in entry["paths"]),
            )
        )
    return Policy(
        high_risk_paths=tuple(str(p) for p in data["high_risk_paths"]),
        verification_paths=tuple(str(p) for p in data["verification_paths"]),
        ui_paths=tuple(str(p) for p in data["ui_paths"]),
        motion_paths=tuple(str(p) for p in data["motion_paths"]),
        weakening_rules=tuple(rules),
    )


def _read_git_diff(repo: Path, base: str, head: str) -> tuple[list[str], list[tuple[str, int, str]]]:
    safe_base = validate_git_ref(base)
    safe_head = validate_git_ref(head)
    rev_range = f"{safe_base}...{safe_head}"
    name_proc = subprocess.run(
        ["git", "diff", "--name-only", "-z", "--no-renames", "--no-ext-diff", rev_range, "--"],
        cwd=repo,
        check=False,
        capture_output=True,
        text=False,
        shell=False,
    )
    if name_proc.returncode != 0:
        err_msg = name_proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git diff --name-only failed: {err_msg}")
    diff_proc = subprocess.run(
        ["git", "diff", "--unified=0", "--no-renames", "--no-ext-diff", rev_range, "--"],
        cwd=repo,
        check=False,
        capture_output=True,
        text=False,
        shell=False,
    )
    if diff_proc.returncode != 0:
        err_msg = diff_proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git diff failed: {err_msg}")
    listed_files = [
        normalize_posix_path(f)
        for f in name_proc.stdout.decode("utf-8", errors="strict").split("\0")
        if f.strip()
    ]
    parsed_files, added_lines = parse_unified_diff(diff_proc.stdout.decode("utf-8", errors="strict"))
    merged: list[str] = []
    seen: set[str] = set()
    for f in listed_files + parsed_files:
        if f and f not in seen:
            seen.add(f)
            merged.append(f)
    return merged, added_lines


def _has_finding_citation(integrity_text: str, finding_id: str) -> bool:
    """Require the exact weakening finding ID token (no substring matches or basename waivers)."""
    return bool(re.search(rf"(?<![a-z0-9_-]){re.escape(finding_id.lower())}(?![a-z0-9_-])", integrity_text.lower()))


def _check_proof_section(proof_text: str, errors: list[str]) -> None:
    if not proof_text:
        errors.append("missing Proof section (add '## Proof' with observed commands/evidence)")
        return
    ok_proof, proof_detail = _is_substantive_text(proof_text, min_chars=20)
    if not ok_proof:
        errors.append(f"invalid Proof section: {proof_detail}")
    elif not CONCRETE_PROOF_RE.search(proof_text):
        errors.append(
            "Proof section lacks a concrete proof token "
            "(backticked command, test count/status, URL/image, or file/log path)"
        )


def _check_ui_and_motion(
    code_files: list[str], proof_text: str, policy: Policy, errors: list[str]
) -> tuple[list[str], list[str]]:
    norm_proof = _normalize_prose(proof_text)
    ui_files = [f for f in code_files if matches_any(f, policy.ui_paths)]
    ui_text = _NEGATED_UI_RE.sub("", norm_proof)
    if ui_files and not UI_EVIDENCE_RE.search(ui_text):
        errors.append(
            "UI files changed without visual/runtime evidence in Proof "
            "(mention screenshot, browser, viewport, render, simulator, Maestro, Playwright, "
            f"or 'no visual change'): {', '.join(ui_files[:5])}"
        )
    motion_files = [f for f in code_files if matches_any(f, policy.motion_paths)]
    motion_text = _NEGATED_MOTION_RE.sub("", norm_proof)
    if motion_files and not MOTION_EVIDENCE_RE.search(motion_text):
        errors.append(
            "motion/animation files changed without dynamic evidence in Proof "
            "(static screenshots alone do not prove motion; mention video, recording, frame, fps, "
            f"ffmpeg, playback, motion check, or 'no motion change'): {', '.join(motion_files[:5])}"
        )
    return ui_files, motion_files


def _check_verification_integrity(
    norm_files: list[str], integrity_text: str, policy: Policy, errors: list[str]
) -> list[str]:
    verification_files = [f for f in norm_files if matches_any(f, policy.verification_paths)]
    if not verification_files:
        return []
    if not integrity_text:
        errors.append(
            "verification/test/CI/hook files changed without '## Verification Integrity & Risk' section: "
            + ", ".join(verification_files[:5])
        )
        return verification_files
    ok_int, int_detail = _is_substantive_text(integrity_text, min_chars=20)
    norm_integrity = _normalize_prose(integrity_text)
    positive_integrity = _NEGATED_CONTROL_RE.sub("", norm_integrity)
    if not ok_int:
        errors.append(f"invalid Verification Integrity section: {int_detail}")
    elif not VERIFICATION_JUSTIFICATION_RE.search(positive_integrity):
        errors.append(
            "Verification Integrity section must describe a negative control, planted failure, "
            "or explicit justification for edited verification/CI/hook files"
        )
    return verification_files


def _scan_weakening_patterns(
    added_lines: list[tuple[str, int, str]],
    integrity_text: str,
    policy: Policy,
    errors: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    findings: list[dict[str, Any]] = []
    for file_path, line_no, content in added_lines:
        if _is_doc_file(file_path):
            continue
        for rule in policy.weakening_rules:
            if matches_any(file_path, rule.paths) and rule.regex.search(content):
                findings.append(
                    {
                        "id": rule.id,
                        "file": file_path,
                        "line": line_no,
                        "snippet": content.strip()[:120],
                    }
                )
    unacknowledged: list[dict[str, Any]] = []
    norm_integrity = _normalize_prose(integrity_text)
    positive_integrity = _NEGATED_CONTROL_RE.sub("", norm_integrity)
    has_control = bool(WEAKENING_CONTROL_RE.search(positive_integrity))
    for finding in findings:
        if not (_has_finding_citation(integrity_text, finding["id"]) and has_control):
            unacknowledged.append(finding)
            errors.append(
                f"unacknowledged weakening pattern '{finding['id']}' in {finding['file']}:{finding['line']} "
                "(cite its exact finding id with a negative-control explanation in Verification Integrity & Risk)"
            )
    return findings, unacknowledged


def _check_high_risk_paths(
    norm_files: list[str],
    no_comments_body: str,
    integrity_text: str,
    policy: Policy,
    errors: list[str],
) -> tuple[str, list[str]]:
    high_risk_files = [f for f in norm_files if matches_any(f, policy.high_risk_paths)]
    if not high_risk_files:
        return "standard", []
    stripped_body = _normalize_prose(UNCHECKED_BOX_RE.sub("", no_comments_body))
    if UNSAFE_AUTOMERGE_RE.search(stripped_body):
        errors.append(
            "high-risk files changed; PR must not claim low/standard risk or auto-merge eligibility: "
            + ", ".join(high_risk_files[:5])
        )
    norm_integrity = _normalize_prose(integrity_text)
    if _DENIED_RISK_RE.search(norm_integrity):
        errors.append(
            "high-risk files changed; '## Verification Integrity & Risk' must not deny "
            "human review or high-risk status: "
            + ", ".join(high_risk_files[:5])
        )
    positive_risk_text = _NEGATED_RISK_RE.sub("", norm_integrity)
    if not RISK_ACK_RE.search(positive_risk_text):
        errors.append(
            "high-risk files changed; '## Verification Integrity & Risk' must acknowledge "
            "human review / CODEOWNERS / high-risk surface: "
            + ", ".join(high_risk_files[:5])
        )
    return "high-risk-human-gate", high_risk_files


def evaluate_pr(
    pr_body: str,
    changed_files: list[str],
    added_lines: list[tuple[str, int, str]],
    policy: Policy,
) -> dict[str, Any]:
    errors: list[str] = []
    pr_body = pr_body.replace("\r\n", "\n").replace("\r", "\n")
    no_comments, no_fences = _mask_markdown(pr_body)
    proof_text = extract_section(no_comments, no_fences, PROOF_HEADING_NAMES, INLINE_PROOF_RE)
    integrity_text = extract_section(no_comments, no_fences, INTEGRITY_HEADING_NAMES, INLINE_INTEGRITY_RE)
    norm_files = [normalize_posix_path(f) for f in changed_files if f.strip()]
    code_files = [f for f in norm_files if not _is_doc_file(f)]

    _check_proof_section(proof_text, errors)
    ui_files, motion_files = _check_ui_and_motion(code_files, proof_text, policy, errors)
    verification_files = _check_verification_integrity(norm_files, integrity_text, policy, errors)
    weakening_findings, unacknowledged = _scan_weakening_patterns(
        added_lines, integrity_text, policy, errors
    )
    risk_tier, high_risk_files = _check_high_risk_paths(
        norm_files, no_comments, integrity_text, policy, errors
    )

    return {
        "ok": not errors,
        "risk_tier": risk_tier,
        "changed_files": norm_files,
        "high_risk_files": high_risk_files,
        "verification_files": verification_files,
        "ui_files": ui_files,
        "motion_files": motion_files,
        "weakening_findings": weakening_findings,
        "unacknowledged_weakening": unacknowledged,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check PR evidence, risk tier, and verification integrity.")
    parser.add_argument("--policy", type=Path, default=Path(".github/pr-risk-policy.json"))
    parser.add_argument("--repo", type=Path, default=Path("."))
    body_group = parser.add_mutually_exclusive_group(required=True)
    body_group.add_argument("--pr-body-file", type=Path, help="Path to a file containing the PR body.")
    body_group.add_argument("--pr-body-env", type=str, help="Environment variable name holding the PR body.")
    parser.add_argument("--diff-file", type=Path, help="Path to a unified diff file (instead of --base/--head).")
    parser.add_argument("--base", type=str, help="Base git ref (requires --head).")
    parser.add_argument("--head", type=str, help="Head git ref (requires --base).")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
    except (OSError, ValueError, RecursionError, json.JSONDecodeError) as exc:
        print(f"check-pr-evidence error: {exc}", file=sys.stderr)
        return 2

    if args.pr_body_file is not None:
        try:
            pr_body = args.pr_body_file.read_bytes().decode("utf-8", errors="strict")
        except (OSError, ValueError) as exc:
            print(f"check-pr-evidence error: cannot read PR body file: {exc}", file=sys.stderr)
            return 2
    else:
        raw_env = os.environ.get(args.pr_body_env)
        if raw_env is None:
            print(
                f"check-pr-evidence error: PR body env var {args.pr_body_env!r} is not set",
                file=sys.stderr,
            )
            return 2
        pr_body = raw_env

    if args.diff_file is not None and (args.base or args.head):
        print("check-pr-evidence error: pass either --diff-file or --base/--head, not both", file=sys.stderr)
        return 2
    if args.diff_file is not None:
        try:
            changed_files, added_lines = parse_unified_diff(
                args.diff_file.read_bytes().decode("utf-8", errors="strict")
            )
        except (OSError, ValueError) as exc:
            print(f"check-pr-evidence error: cannot read diff file: {exc}", file=sys.stderr)
            return 2
    elif args.base and args.head:
        try:
            changed_files, added_lines = _read_git_diff(args.repo, args.base, args.head)
        except (ValueError, RuntimeError, OSError) as exc:
            print(f"check-pr-evidence error: {exc}", file=sys.stderr)
            return 2
    else:
        print("check-pr-evidence error: provide --diff-file or both --base and --head", file=sys.stderr)
        return 2

    result = evaluate_pr(pr_body, changed_files, added_lines, policy)
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        status = "OK" if result["ok"] else "FAIL"
        print(
            f"pr-evidence {status}: risk_tier={result['risk_tier']}, "
            f"{len(result['changed_files'])} file(s), "
            f"{len(result['weakening_findings'])} weakening finding(s), "
            f"{len(result['errors'])} error(s)"
        )
        for err in result["errors"]:
            print(f"ERROR: {err}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
