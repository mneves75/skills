#!/usr/bin/env python3
"""Deterministic PR evidence, risk-tier, and verification-integrity guard.

Python 3.11+, standard library only. Single-file portable script.

Checks:
  1. Single substantive Proof section (ignores fenced code blocks when locating
     headings, strips HTML comments and unchecked checkboxes, rejects duplicates,
     placeholders, and prose without concrete proof tokens).
  2. UI and motion evidence requirements (ignores negated disclaimers including
     colon/copula forms; static screenshots alone do not satisfy motion).
  3. Structured key-value fields inside a single '## Verification Integrity & Risk'
     section:
       - Risk-Gate: human-review-required | standard
       - Negative-Control: <concrete non-refusal command/proof >= 20 chars>
       - Weakening-Exceptions: <none | comma-separated exact ASCII finding IDs>
     Conditional requirements: Risk-Gate is required when high-risk paths change;
     Negative-Control when verification/test/CI/hook paths or weakening patterns change;
     Weakening-Exceptions when added non-doc lines trigger weakening rules.
     Rejects duplicate headings/fields, fields inside comments/fences/blockquotes/
     unchecked checkboxes/indented lines, link/HTML smuggling, backtick-pair smuggling,
     and contradicting low/standard risk declarations anywhere in the PR body when
     high-risk files change.
  4. Server-side high-risk surface classification (`high-risk-human-gate` vs `standard`).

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
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
UNCHECKED_BOX_RE = re.compile(r"^\s*[-*+]\s+\[\s\]\s.*$", re.MULTILINE)
CHECKED_BOX_PREFIX_RE = re.compile(r"^\s*[-*+]\s+\[[xX]\]\s*", re.MULTILINE)
HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+([^\r\n]*?))?[ \t]*$", re.MULTILINE)
PROOF_HEADING_NAMES = frozenset({"proof", "verification", "testing", "evidence"})
INTEGRITY_HEADING_NAMES = frozenset(
    {
        "verification integrity",
        "verification integrity & risk",
        "verification integrity and risk",
    }
)
STRUCTURED_FIELD_RE = re.compile(
    r"^(?:[-*+][ \t]+(?:\[[xX]\][ \t]+)?)?"
    r"(?:\*\*(Risk-Gate|Negative-Control|Weakening-Exceptions)(?:\*\*[ \t]*:|[ \t]*:\*\*)"
    r"|(Risk-Gate|Negative-Control|Weakening-Exceptions)[ \t]*:)"
    r"[ \t]*(.*)$",
    re.IGNORECASE,
)
ANY_RISK_GATE_LINE_RE = re.compile(
    r"^[ \t]*(?:[-*+][ \t]+(?:\[[xX]\][ \t]+)?)?Risk-Gate[ \t]*:[ \t]*(.*)$",
    re.IGNORECASE,
)
UNCHECKED_START_RE = re.compile(r"^ {0,3}[-*+][ \t]+\[[ \t]\](?:[ \t]|$)")
BLOCKQUOTE_START_RE = re.compile(r"^ {0,3}>")
ALLOWED_RISK_GATES = frozenset({"standard", "human-review-required"})
FINDING_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CHECKED_LOW_RISK_RE = re.compile(
    r"^[ \t]*[-*+][ \t]+\[[xX]\][ \t]+(?:`|[*_]{2})?(?:standard|low)(?:`|[*_]{2})?(?:[ \t]*risk)?(?:[ \t]*$|[ \t]*[\(:;—–-])",
    re.IGNORECASE,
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
    r"https?://\S+"
    r"|!\[[^\]]*\]\([^)]+\)"
    r"|\b\d+\s+(?:pass(?:ed|ing)?|fail(?:ed|ing)?|tests?|checks?|assertions?|errors?|warnings?|ok)\b"
    r"|\b0\s+fail(?:s|ed|ures?)?\b"
    r"|\bexit(?:\s+code)?\s+0\b"
    r"|\b(?:PASS|OK)\b"
    r"|(?:\./|~/)[A-Za-z0-9._/-]+"
    r"|(?:[A-Za-z0-9._-]+/){2,}[A-Za-z0-9._-]+"
    r"|[A-Za-z0-9._/-]+\.(?:log|png|jpe?g|webp|gif|mp4|webm|mov|json|txt|py|ts|tsx|js|sh)\b"
)
NEGATIVE_CONTROL_PROOF_RE = re.compile(
    r"https?://\S+"
    r"|!\[[^\]]*\]\([^)]+\)"
    r"|\b\d+\s+(?:pass(?:ed|ing)?|fail(?:ed|ing)?|tests?|checks?|assertions?|errors?|warnings?|ok)\b"
    r"|\b0\s+fail(?:s|ed|ures?)?\b"
    r"|\bexits?(?:\s+code)?\s+\d+\b"
    r"|\b(?:FAIL|PASS|OK)\b"
    r"|(?:\./|~/)[A-Za-z0-9._/-]+"
    r"|(?:[A-Za-z0-9._-]+/){2,}[A-Za-z0-9._-]+"
    r"|[A-Za-z0-9._/-]+\.(?:log|png|jpe?g|webp|gif|mp4|webm|mov|json|txt|py|ts|tsx|js|sh)\b"
)
_UI_TERMS = r"(?:screenshots?|captures?|browser|viewports?|renders?|rendered|simulators?|maestro|playwright|agent-browser)"
_MOTION_TERMS = r"(?:videos?|recordings?|frames?|fps|ffmpeg|playback|motion checks?|screen recordings?)"
_UNAVAILABLE_STATES = (
    r"(?:none|n/?a|missing|absent|no|false|skipped|omitted|unavailable|unrecorded|pending|deferred|todo|tbd|blocked|failed"
    r"|not\s+(?:taken|captured|available|recorded|run|performed|included|provided|applicable|needed|verified))"
)
_NEGATED_UI_RE = re.compile(
    rf"\b(?:no|not|without|didn't|did not|never|skip(?:ped)?|unable to|missing)\s+(?:[a-z]+\s+){{0,2}}{_UI_TERMS}\b"
    rf"|\b{_UI_TERMS}(?:\s*[:=]\s*|\s+(?:is|was|were|are)\s+){_UNAVAILABLE_STATES}\b",
    re.IGNORECASE,
)
_NEGATED_MOTION_RE = re.compile(
    rf"\b(?:no|not|without|didn't|did not|never|skip(?:ped)?|unable to|missing)\s+(?:[a-z]+\s+){{0,2}}{_MOTION_TERMS}\b"
    rf"|\b{_MOTION_TERMS}(?:\s*[:=]\s*|\s+(?:is|was|were|are)\s+){_UNAVAILABLE_STATES}\b",
    re.IGNORECASE,
)
_REFUSAL_VALUE_RE = re.compile(
    r"^\s*[-–—*•]*\s*(?:none|n/?a|tbd|todo|tba|skipped|omitted|missing|absent|false|no)\b"
    r"|(?<![a-z0-9_])(?<![a-z0-9]-)(?:"
    r"(?:not|never)\s+(?:yet\s+)?(?:run|ran|tested|executed|performed|applicable|needed|added)"
    r"|(?:didn't|did\s+not|wasn't|was\s+not|weren't|were\s+not|isn't|is\s+not|aren't|are\s+not|won't|will\s+not)\s+(?:be\s+)?(?:run|ran|tested|executed|performed|added)"
    r"|unable\s+to\s+(?:run|test|execute|verify|perform)"
    r"|(?<!do not )(?<!don't )(?<!never )(?<!not )(?:skipped|omitted)\s+(?:running|testing|executing|verifying|checking|the\s+(?:negative[\s-]control|planted[\s-](?:failure|regression|violation)|control)|(?:negative[\s-]control|planted[\s-](?:failure|regression|violation)|control))"
    r"|(?:no|without|missing|absent)\s+(?:negative[\s-]control|planted[\s-](?:failure|regression|violation)|control)"
    r"|(?:negative[\s-]control|planted[\s-](?:failure|regression|violation)|control)(?:\s*[:=]\s*|\s+(?:is|was|were|are)\s+|\s+)(?:none|n/?a|no|false|missing|absent|skipped|omitted|(?:not|wasn't|weren't|isn't|aren't)\s+(?:run|tested|executed|performed|applicable|needed|verified))"
    r")\b",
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


def _extract_heading_sections(
    no_comments: str, no_fences: str, names: frozenset[str]
) -> list[tuple[str, str]]:
    headings = list(HEADING_RE.finditer(no_fences))
    sections: list[tuple[str, str]] = []
    for idx, match in enumerate(headings):
        level = len(match.group(1))
        raw_title = (match.group(2) or "").strip()
        raw_title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", raw_title).strip()
        title = re.sub(r"\s+", " ", raw_title.lower()).rstrip(":")
        if title in names:
            start = match.end()
            end = len(no_comments)
            for nxt in headings[idx + 1 :]:
                if len(nxt.group(1)) <= level:
                    end = nxt.start()
                    break
            sections.append((no_comments[start:end], no_fences[start:end]))
    return sections


def _split_code_spans(text: str) -> tuple[str, list[str]]:
    """Split text into (non-code visible text, matched inline code spans) per CommonMark runs.

    Matches an opening run of k backticks only to a closing run of exactly k backticks on
    the same line, so two whitespace-only code spans can never manufacture a span from
    intervening prose.
    """
    visible_lines: list[str] = []
    spans: list[str] = []
    for line in _split_lf_lines(text):
        out: list[str] = []
        i = 0
        n = len(line)
        while i < n:
            if line[i] != "`":
                out.append(line[i])
                i += 1
                continue
            run_end = i
            while run_end < n and line[run_end] == "`":
                run_end += 1
            k = run_end - i
            j = run_end
            close_pos = -1
            while j < n:
                if line[j] != "`":
                    j += 1
                    continue
                c_end = j
                while c_end < n and line[c_end] == "`":
                    c_end += 1
                if c_end - j == k:
                    close_pos = j
                    break
                j = c_end
            if close_pos != -1:
                spans.append(line[run_end:close_pos])
                out.append(" ")
                i = close_pos + k
            else:
                out.append(line[i:run_end])
                i = run_end
        visible_lines.append("".join(out))
    return "\n".join(visible_lines), spans


def _strip_fence_marker_lines(text: str) -> str:
    """Drop outer fenced code block opener/closer lines while keeping fence content."""
    out: list[str] = []
    in_fence: str | None = None
    for line in _split_lf_lines(text):
        if in_fence is not None:
            close_re = rf"^[ \t]*{re.escape(in_fence[0])}{{{len(in_fence)},}}[ \t]*$"
            if re.match(close_re, line):
                in_fence = None
                continue
            out.append(line)
            continue
        fence_m = FENCE_RE.match(line)
        if fence_m:
            in_fence = fence_m.group(1)
            continue
        out.append(line)
    return "\n".join(out)


def _scan_balanced(text: str, start: int, open_ch: str, close_ch: str) -> int:
    depth = 1
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _strip_markdown_links(text: str, *, keep_images: bool = False) -> str:
    """Replace [label](dest) with label using balanced delimiters so URLs cannot leak."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "`":
            run_end = i
            while run_end < n and text[run_end] == "`":
                run_end += 1
            k = run_end - i
            j = run_end
            close_end = -1
            while j < n:
                if text[j] != "`":
                    j += 1
                    continue
                c_end = j
                while c_end < n and text[c_end] == "`":
                    c_end += 1
                if c_end - j == k:
                    close_end = c_end
                    break
                j = c_end
            if close_end != -1:
                out.append(text[i:close_end])
                i = close_end
                continue
            out.append(text[i:run_end])
            i = run_end
            continue
        is_image = text[i] == "!" and i + 1 < n and text[i + 1] == "["
        if is_image or text[i] == "[":
            bracket_start = i + 1 if is_image else i
            bracket_end = _scan_balanced(text, bracket_start + 1, "[", "]")
            if bracket_end != -1 and bracket_end + 1 < n and text[bracket_end + 1] == "(":
                paren_end = _scan_balanced(text, bracket_end + 2, "(", ")")
                if paren_end != -1:
                    if is_image and keep_images:
                        out.append(text[i : paren_end + 1])
                    else:
                        out.append(text[bracket_start + 1 : bracket_end])
                    i = paren_end + 1
                    continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _has_proof_token(text: str, pattern: re.Pattern[str]) -> bool:
    visible, code_spans = _split_code_spans(text)
    if any(span.strip() for span in code_spans):
        return True
    return bool(pattern.search(visible))


def _normalize_prose(text: str) -> str:
    """Strip inline Markdown emphasis, link destinations, inline HTML tags, and collapse whitespace."""
    out = _strip_markdown_links(text, keep_images=True)
    out = re.sub(r"</?(?!img\b)[a-z][a-z0-9]*\b[^>]*>", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\\([*_`:\-])", r"\1", out)
    out = re.sub(r"\*\*|__|(?<!`)`(?!`)", "", out)
    out = re.sub(r"(?<!\w)[*_]+|[*_]+(?!\w)", "", out)
    return _collapse_ws(out)


def _unwrap_single_backticks(token: str) -> str:
    t = token.strip()
    if len(t) >= 3 and t[0] == "`" and t[-1] == "`" and "`" not in t[1:-1]:
        return t[1:-1]
    return t


def _parse_structured_fields(integrity_no_fences: str, errors: list[str]) -> dict[str, str]:
    """Parse column-0 structured fields, ignoring blockquotes, unchecked items, and continuations."""
    fields: dict[str, str] = {}
    in_blocked_context = False
    for line in _split_lf_lines(integrity_no_fences):
        if line.strip() == "":
            in_blocked_context = False
            continue
        if BLOCKQUOTE_START_RE.match(line) or UNCHECKED_START_RE.match(line):
            in_blocked_context = True
            continue
        if in_blocked_context:
            continue
        match = STRUCTURED_FIELD_RE.match(line)
        if not match:
            continue
        key = (match.group(1) or match.group(2)).lower()
        val = match.group(3).strip()
        if key in fields:
            errors.append(f"duplicate '{key}' field in '## Verification Integrity & Risk'")
        else:
            fields[key] = val
    return fields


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


def _check_proof_section(proof_text: str, errors: list[str]) -> None:
    if not proof_text:
        errors.append("missing Proof section (add '## Proof' with observed commands/evidence)")
        return
    ok_proof, proof_detail = _is_substantive_text(proof_text, min_chars=20)
    if not ok_proof:
        errors.append(f"invalid Proof section: {proof_detail}")
        return
    unwrapped = _strip_markdown_links(_strip_fence_marker_lines(proof_text), keep_images=True)
    if not _has_proof_token(unwrapped, CONCRETE_PROOF_RE):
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


def _parse_weakening_exceptions(fields: dict[str, str], errors: list[str]) -> set[str]:
    if "weakening-exceptions" not in fields:
        return set()
    raw = fields["weakening-exceptions"].strip()
    if not raw:
        errors.append("empty 'Weakening-Exceptions:' field (use 'none' or comma-separated exact finding IDs)")
        return set()
    parts = raw.split(",")
    if len(parts) == 1 and _unwrap_single_backticks(parts[0]) == "none":
        return set()
    declared: set[str] = set()
    for part in parts:
        token = _unwrap_single_backticks(part)
        if not token or token == "none" or not FINDING_ID_RE.fullmatch(token):
            errors.append(
                f"invalid token {part.strip()!r} in 'Weakening-Exceptions:' "
                "(use 'none' or comma-separated exact lowercase ASCII finding IDs)"
            )
            continue
        if token in declared:
            errors.append(f"duplicate finding id {token!r} in 'Weakening-Exceptions:'")
            continue
        declared.add(token)
    return declared


def _scan_weakening_patterns(
    added_lines: list[tuple[str, int, str]],
    declared_ids: set[str],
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
    for finding in findings:
        if finding["id"] not in declared_ids:
            unacknowledged.append(finding)
            errors.append(
                f"unacknowledged weakening pattern '{finding['id']}' in {finding['file']}:{finding['line']} "
                "(list its exact finding id in 'Weakening-Exceptions:' and provide 'Negative-Control:')"
            )
    found_ids = {finding["id"] for finding in findings}
    for extra_id in sorted(declared_ids - found_ids):
        errors.append(
            f"unexpected finding id '{extra_id}' in 'Weakening-Exceptions:' "
            "(not present in detected weakening findings)"
        )
    return findings, unacknowledged


def _check_negative_control(
    verification_files: list[str],
    weakening_findings: list[dict[str, Any]],
    integrity_present: bool,
    fields: dict[str, str],
    errors: list[str],
) -> None:
    if not verification_files and not weakening_findings:
        return
    if not integrity_present:
        targets = ", ".join(verification_files[:5]) if verification_files else "added weakening pattern(s)"
        errors.append(
            "verification/test/CI/hook files or weakening patterns changed without "
            f"'## Verification Integrity & Risk' section ('Negative-Control:' required): {targets}"
        )
        return
    if "negative-control" not in fields:
        errors.append(
            "missing 'Negative-Control:' field in '## Verification Integrity & Risk' "
            "(provide a concrete command/proof >= 20 chars showing the check still fails on broken input)"
        )
        return
    raw_val = fields["negative-control"]
    visible_raw = re.sub(
        r"</?[a-z][a-z0-9]*\b[^>]*>",
        "",
        _strip_markdown_links(raw_val, keep_images=False),
        flags=re.IGNORECASE,
    )
    visible_norm = _normalize_prose(visible_raw)
    if len(visible_norm) < 20:
        errors.append(
            f"invalid 'Negative-Control:' field: too short ({len(visible_norm)} chars, need >= 20)"
        )
    elif _normalize_phrase(visible_norm) in PLACEHOLDER_PHRASES:
        errors.append(
            f"invalid 'Negative-Control:' field: placeholder text only ({visible_norm!r})"
        )
    elif _REFUSAL_VALUE_RE.search(visible_norm):
        errors.append(
            f"invalid 'Negative-Control:' field: refusal or negated control ({visible_norm!r})"
        )
    elif not _has_proof_token(visible_raw, NEGATIVE_CONTROL_PROOF_RE):
        errors.append(
            "invalid 'Negative-Control:' field: lacks a concrete proof token "
            "(backticked command, exit code, test count/status, URL/image, or file/log path)"
        )


def _check_high_risk_paths(
    norm_files: list[str],
    no_fences: str,
    integrity_present: bool,
    fields: dict[str, str],
    policy: Policy,
    errors: list[str],
) -> tuple[str, list[str]]:
    gate_val = ""
    if "risk-gate" in fields:
        gate_val = _unwrap_single_backticks(fields["risk-gate"]).lower()
        if gate_val not in ALLOWED_RISK_GATES:
            errors.append(
                f"invalid 'Risk-Gate:' value {fields['risk-gate']!r} "
                "(expected 'human-review-required' or 'standard')"
            )
    high_risk_files = [f for f in norm_files if matches_any(f, policy.high_risk_paths)]
    if not high_risk_files:
        return "standard", []
    if not integrity_present:
        errors.append(
            "high-risk files changed; add '## Verification Integrity & Risk' with "
            "'Risk-Gate: human-review-required': "
            + ", ".join(high_risk_files[:5])
        )
    elif "risk-gate" not in fields:
        errors.append(
            "high-risk files changed; missing 'Risk-Gate: human-review-required' in "
            "'## Verification Integrity & Risk': "
            + ", ".join(high_risk_files[:5])
        )
    elif gate_val != "human-review-required":
        errors.append(
            f"high-risk files changed; 'Risk-Gate:' must be 'human-review-required' (got {fields['risk-gate']!r}): "
            + ", ".join(high_risk_files[:5])
        )
    body_no_unchecked = UNCHECKED_BOX_RE.sub("", no_fences)
    for line in _split_lf_lines(body_no_unchecked):
        norm_line = _normalize_prose(line)
        match = ANY_RISK_GATE_LINE_RE.match(norm_line)
        if match:
            val = match.group(1).strip().lower()
            if val != "human-review-required":
                errors.append(
                    f"high-risk files changed; contradicting 'Risk-Gate: {match.group(1).strip()}' "
                    "found in PR body: "
                    + ", ".join(high_risk_files[:5])
                )
        elif CHECKED_LOW_RISK_RE.match(line):
            errors.append(
                "high-risk files changed; PR body checks a low/standard risk option: "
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

    proof_sections = _extract_heading_sections(no_comments, no_fences, PROOF_HEADING_NAMES)
    if len(proof_sections) > 1:
        errors.append("duplicate Proof section heading (keep exactly one '## Proof' section)")
        proof_text = ""
    elif proof_sections:
        proof_text = UNCHECKED_BOX_RE.sub("", proof_sections[0][0]).strip()
    else:
        proof_text = ""

    integrity_sections = _extract_heading_sections(no_comments, no_fences, INTEGRITY_HEADING_NAMES)
    integrity_present = len(integrity_sections) == 1
    if len(integrity_sections) > 1:
        errors.append(
            "duplicate Verification Integrity section heading "
            "(keep exactly one '## Verification Integrity & Risk' section)"
        )
        integrity_no_fences = ""
    elif integrity_sections:
        integrity_no_fences = integrity_sections[0][1].strip("\r\n")
    else:
        integrity_no_fences = ""

    fields = _parse_structured_fields(integrity_no_fences, errors) if integrity_present else {}
    declared_ids = _parse_weakening_exceptions(fields, errors)
    norm_files = [normalize_posix_path(f) for f in changed_files if f.strip()]
    code_files = [f for f in norm_files if not _is_doc_file(f)]
    verification_files = [f for f in norm_files if matches_any(f, policy.verification_paths)]

    if len(proof_sections) <= 1:
        _check_proof_section(proof_text, errors)
    ui_files, motion_files = _check_ui_and_motion(code_files, proof_text, policy, errors)
    weakening_findings, unacknowledged = _scan_weakening_patterns(
        added_lines, declared_ids, policy, errors
    )
    if len(integrity_sections) <= 1:
        _check_negative_control(
            verification_files, weakening_findings, integrity_present, fields, errors
        )
    risk_tier, high_risk_files = _check_high_risk_paths(
        norm_files, no_fences, integrity_present, fields, policy, errors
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
