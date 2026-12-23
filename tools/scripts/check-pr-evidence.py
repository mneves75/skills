#!/usr/bin/env python3
"""Deterministic PR evidence, risk-tier, and verification-integrity guard.

Python 3.11+, standard library only. Single-file portable script.

Validates a single blank-line-isolated column-0 fenced ```pr-evidence JSON block
(schema "pr-evidence-1") in the PR body. The opener must appear at the start of the PR
body or immediately after an ASCII blank line, outside outer fences and HTML block
types 1–5; CI verifies structural attestation while CODEOWNERS / human review verifies
semantics.

Required top-level JSON keys:
  - schema: "pr-evidence-1"
  - proof_commands: non-empty array of {"command": str, "result": str}
  - risk_gate: "standard" | "human-review-required"
  - weakening_exceptions: array of exact lowercase ASCII finding IDs

Conditional top-level JSON keys (may be omitted or null when not triggered; always
validated when non-null):
  - ui_evidence: {"status": "verified" | "no-visual-change" | "not-applicable", "summary": str}
    (required when UI paths change; "not-applicable" rejected for UI diffs)
  - motion_evidence: {"status": "verified" | "no-motion-change" | "not-applicable", "kind": str, "summary": str}
    (required when motion paths change; "verified" requires kind in video|recording|frames|playback)
  - negative_control: {"command": str, "failed_as_expected": true, "observed_failure": str}
    (required when verification/test/CI/hook paths or weakening patterns change)

Exit codes:
  0: all checks passed
  1: one or more evidence/integrity checks failed
  2: usage, policy, input, or git error
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import html.entities
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from typing import Any

REQUIRED_POLICY_SCHEMA = "pr-risk-policy-1"
REQUIRED_EVIDENCE_SCHEMA = "pr-evidence-1"
DOC_SUFFIXES = frozenset({".md", ".txt"})
SAFE_REF_RE = re.compile(r"^[A-Za-z0-9._/@^{}~:-]+$")
OPEN_FENCE_RE = re.compile(r"^( {0,3})(`{3,}|~{3,})([^\r\n]*)$")
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
FINDING_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

HTML_BLOCK_PAIRS: tuple[tuple[re.Pattern[str], re.Pattern[str]], ...] = (
    (
        re.compile(r"^ {0,3}<(?:pre|script|style|textarea)(?:[ \t>]|$)", re.IGNORECASE | re.ASCII),
        re.compile(r"</(?:pre|script|style|textarea)>", re.IGNORECASE | re.ASCII),
    ),
    (re.compile(r"^ {0,3}<!--"), re.compile(r"-->")),
    (re.compile(r"^ {0,3}<\?"), re.compile(r"\?>")),
    (re.compile(r"^ {0,3}<![A-Za-z]"), re.compile(r">")),
    (re.compile(r"^ {0,3}<!\[CDATA\["), re.compile(r"\]\]>")),
)
HTML_TYPE6_START_RE = re.compile(
    r"^</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup"
    r"|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset"
    r"|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol"
    r"|optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr"
    r"|track|ul)(?:[ \t>]|/>|$)",
    re.IGNORECASE | re.ASCII,
)
UNQUOTED_ATTR_BAD_CHARS = frozenset(" \t\"'=<>`")
COMMONMARK_INFO_TOKEN_RE = re.compile(
    r'\\([!"#$%&\'()*+,\-./:;<=>?@\[\\\]^_`{|}~])'
    r"|&#([0-9]{1,7});"
    r"|&#[xX]([0-9A-Fa-f]{1,6});"
    r"|&([A-Za-z][A-Za-z0-9]{1,31});"
)

ALLOWED_TOP_KEYS = frozenset(
    {
        "schema",
        "proof_commands",
        "ui_evidence",
        "motion_evidence",
        "risk_gate",
        "negative_control",
        "weakening_exceptions",
    }
)
ALLOWED_RISK_GATES = frozenset({"standard", "human-review-required"})
ALLOWED_UI_STATUSES = frozenset({"verified", "no-visual-change", "not-applicable"})
ALLOWED_MOTION_STATUSES = frozenset({"verified", "no-motion-change", "not-applicable"})
ALLOWED_MOTION_KINDS = frozenset({"video", "recording", "frames", "playback"})

PLACEHOLDER_PHRASES = frozenset(
    {
        "tbd",
        "todo",
        "tba",
        "n/a",
        "na",
        "none",
        "null",
        "unavailable",
        "unrecorded",
        "pending",
        "deferred",
        "skipped",
        "omitted",
        "missing",
        "absent",
        "not run",
        "not tested",
        "not yet run",
        "not yet available",
        "not yet recorded",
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
        "ok",
    }
)
CONCRETE_RESULT_PHRASE_RE = re.compile(
    r"\b\d+\s+(?:pass(?:ed|ing)?|fail(?:ed|ing)?|tests?|checks?|assertions?|errors?|warnings?|files?|skills?|cases?|anchors?|ok)\b"
    r"|\b0\s+fail(?:s|ed|ures?)?\b"
    r"|\bexit(?:ed|s)?(?:\s+code)?\s+0\b"
    r"|\b(?:PASS|OK)\b"
)
RESULT_FILE_SUFFIXES = (
    ".log",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".mp4",
    ".webm",
    ".mov",
    ".json",
    ".txt",
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".sh",
)
RESULT_REL_PATH_RE = re.compile(r"^(?:\./|~/)[A-Za-z0-9._/-]+$")
RESULT_STEM_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
RESULT_MULTI_SEGMENT_RE = re.compile(r"^/?[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+){2,}$")
GIT_ESCAPE_MAP = {"\\": "\\", '"': '"', "t": "\t", "n": "\n", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}
GIT_DIFF_CHUNK_SIZE = 200
CONCRETE_FAILURE_RE = re.compile(
    r"\b(?:exit(?:ed|s)?(?:\s+code)?\s+[1-9]\d*"
    r"|fail(?:s|ed|ing|ure)?"
    r"|errors?"
    r"|reject(?:s|ed)?"
    r"|refus(?:es|ed)"
    r"|block(?:s|ed)?"
    r"|denied"
    r"|invalid"
    r"|mismatch"
    r"|assertionerror)\b",
    re.IGNORECASE,
)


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


def _collapse_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_lf_lines(text: str) -> list[str]:
    """Split strictly on LF so bare CR, form-feed, and Unicode separators stay inside lines."""
    if not text:
        return []
    parts = text.split("\n")
    return parts[:-1] if text.endswith("\n") else parts


def _normalize_phrase(text: str) -> str:
    return re.sub(r"[^a-z0-9/ ]+", "", text.lower()).strip()


def _has_concrete_result_token(result: str) -> bool:
    if CONCRETE_RESULT_PHRASE_RE.search(result):
        return True
    for raw_tok in result.split():
        tok = raw_tok.lstrip("([<'\"").rstrip(".,;:!?\"')]>")
        if tok.startswith("http://") and len(tok) > len("http://"):
            return True
        if tok.startswith("https://") and len(tok) > len("https://"):
            return True
        if (
            tok.startswith(("./", "~/"))
            and RESULT_REL_PATH_RE.fullmatch(tok) is not None
            and any(c.isalnum() or c in "_-" for c in tok[2:])
        ):
            return True
        if tok.count("/") >= 2 and RESULT_MULTI_SEGMENT_RE.fullmatch(tok):
            return True
        if tok.lower().endswith(RESULT_FILE_SUFFIXES):
            stem, _ = tok.rsplit(".", 1)
            if stem and RESULT_STEM_RE.fullmatch(stem) is not None and (stem[-1].isalnum() or stem[-1] in "_-"):
                return True
    return False


def _is_html_type7_line(line: str) -> bool:
    """Match CommonMark §4.6 Type 7 standalone open/closing tag lines at column 0 in O(n) time."""
    if not line.startswith("<"):
        return False
    n = len(line)
    i = 1
    if i >= n:
        return False
    is_close = line[i] == "/"
    if is_close:
        i += 1
    if i >= n or not (line[i].isascii() and line[i].isalpha()):
        return False
    i += 1
    while i < n and ((line[i].isascii() and line[i].isalnum()) or line[i] == "-"):
        i += 1
    if is_close:
        while i < n and line[i] in (" ", "\t"):
            i += 1
        return i < n and line[i] == ">" and line[i + 1 :].strip(" \t") == ""
    while i < n:
        ws = 0
        while i < n and line[i] in (" ", "\t"):
            ws += 1
            i += 1
        if i >= n:
            return False
        if line[i] == ">":
            return line[i + 1 :].strip(" \t") == ""
        if line[i] == "/" and i + 1 < n and line[i + 1] == ">":
            return line[i + 2 :].strip(" \t") == ""
        if ws == 0:
            return False
        if not ((line[i].isascii() and line[i].isalpha()) or line[i] in ("_", ":")):
            return False
        i += 1
        while i < n and ((line[i].isascii() and line[i].isalnum()) or line[i] in ("_", ".", ":", "-")):
            i += 1
        after_name = i
        while i < n and line[i] in (" ", "\t"):
            i += 1
        if i < n and line[i] == "=":
            i += 1
            while i < n and line[i] in (" ", "\t"):
                i += 1
            if i >= n:
                return False
            if line[i] in ('"', "'"):
                quote = line[i]
                i += 1
                while i < n and line[i] != quote:
                    i += 1
                if i >= n:
                    return False
                i += 1
            else:
                val_start = i
                while i < n and line[i] not in UNQUOTED_ATTR_BAD_CHARS:
                    i += 1
                if i == val_start:
                    return False
        else:
            i = after_name
    return False


def _replace_commonmark_info_token(match: re.Match[str]) -> str:
    esc, dec, hx, named = match.groups()
    if esc is not None:
        return esc
    if dec is not None or hx is not None:
        cp = int(dec, 10) if dec is not None else int(hx, 16)
        if cp == 0 or cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
            return "\ufffd"
        return chr(cp)
    assert named is not None
    return html.entities.html5.get(f"{named};", match.group(0))


def _decode_info_text(text: str) -> str:
    once = COMMONMARK_INFO_TOKEN_RE.sub(_replace_commonmark_info_token, text)
    return COMMONMARK_INFO_TOKEN_RE.sub(_replace_commonmark_info_token, once)


def _info_has_pr_evidence_tag(info: str) -> bool:
    stripped = info.strip()
    if not stripped:
        return False
    first_raw = stripped.split(None, 1)[0]
    decoded_first = _decode_info_text(first_raw)
    decoded_all = _decode_info_text(stripped)
    first_decoded = decoded_all.split(None, 1)[0] if decoded_all.strip() else ""
    return decoded_first == "pr-evidence" or first_decoded == "pr-evidence"


def _classify_fence_opener(line: str) -> tuple[str, str, int, bool, bool] | None:
    m = OPEN_FENCE_RE.match(line)
    if not m:
        return None
    indent, ticks, info = m.group(1), m.group(2), m.group(3)
    if ticks[0] == "`" and "`" in info:
        return None
    info_s = info.strip(" \t")
    is_exact = info_s == "pr-evidence"
    is_like = is_exact or _info_has_pr_evidence_tag(info)
    return indent, ticks[0], len(ticks), is_exact, is_like


def _extract_pr_evidence_blocks(pr_body: str) -> tuple[list[str], bool, list[str]]:
    """Extract blank-line-isolated column-0 fenced ```pr-evidence blocks in O(n) time.

    Strict top-level block grammar: persistent fence and HTML block state (Types 1–7)
    may only start at column 0 at BOF or immediately after an ASCII space/tab blank
    line (§2.2). Non-top-level fence openers, non-top-level unclosed HTML Types 1–5
    openers, and entity/escape/trailing-token `pr-evidence` info strings emit
    fail-closed placement errors instead of leaking parser state across blank lines.
    """
    blocks: list[str] = []
    placement_errors: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    in_target = False
    html_end_re: re.Pattern[str] | None = None
    html_end_blank = False
    prev_is_blank = True
    buf: list[str] = []

    def _add_placement_error(msg: str) -> None:
        if msg not in placement_errors:
            placement_errors.append(msg)

    for line in _split_lf_lines(pr_body):
        if fence_char is not None:
            close_re = rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$"
            if re.match(close_re, line):
                if in_target:
                    blocks.append("\n".join(buf))
                fence_char = None
                fence_len = 0
                in_target = False
                buf = []
                prev_is_blank = False
            elif in_target:
                buf.append(line)
            continue

        if html_end_re is not None:
            if html_end_re.search(line):
                html_end_re = None
                prev_is_blank = False
            continue

        if html_end_blank:
            if line.strip(" \t") == "":
                html_end_blank = False
                prev_is_blank = True
            continue

        if line.strip(" \t") == "":
            prev_is_blank = True
            continue

        is_top_level = prev_is_blank and not line.startswith(" ")

        fence = _classify_fence_opener(line)
        if fence is not None:
            indent, f_char, f_len, is_exact, is_like = fence
            if is_top_level:
                fence_char = f_char
                fence_len = f_len
                buf = []
                if is_exact:
                    in_target = True
                else:
                    in_target = False
                    if is_like:
                        _add_placement_error(
                            "'pr-evidence' fenced block must use exact info string 'pr-evidence' "
                            "without entities, escapes, or trailing tokens"
                        )
            elif is_like:
                if indent != "":
                    _add_placement_error("'pr-evidence' fenced block must start at column 0")
                elif not is_exact:
                    _add_placement_error(
                        "'pr-evidence' fenced block must use exact info string 'pr-evidence' "
                        "without entities, escapes, or trailing tokens"
                    )
                else:
                    _add_placement_error(
                        "'pr-evidence' fenced block must start at the beginning of the PR body "
                        "or after an ASCII blank line"
                    )
            else:
                _add_placement_error(
                    "ambiguous non-top-level fenced code block; place fenced code blocks "
                    "at column 0 after a blank line"
                )
            prev_is_blank = False
            continue

        matched_html = False
        for start_re, end_re in HTML_BLOCK_PAIRS:
            if start_re.match(line):
                if not end_re.search(line):
                    if is_top_level:
                        html_end_re = end_re
                    else:
                        _add_placement_error(
                            "ambiguous non-top-level unclosed HTML block; place multiline HTML blocks "
                            "at column 0 after a blank line"
                        )
                prev_is_blank = False
                matched_html = True
                break
        if matched_html:
            continue

        if is_top_level and (HTML_TYPE6_START_RE.match(line) or _is_html_type7_line(line)):
            html_end_blank = True
            prev_is_blank = False
            continue

        prev_is_blank = False

    return blocks, fence_char is not None and in_target, placement_errors


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = val
    return obj


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"non-standard JSON constant not allowed: {token!r}")


def _parse_evidence_json(raw: str, errors: list[str]) -> dict[str, Any] | None:
    try:
        data = json.loads(
            raw,
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        errors.append(f"invalid 'pr-evidence' JSON: {exc}")
        return None
    if type(data) is not dict:
        errors.append("'pr-evidence' JSON root must be an object")
        return None
    if data.get("schema") != REQUIRED_EVIDENCE_SCHEMA:
        errors.append(f"'pr-evidence' schema must be {REQUIRED_EVIDENCE_SCHEMA!r}")
        return None
    unknown_keys = sorted(set(data.keys()) - ALLOWED_TOP_KEYS)
    if unknown_keys:
        errors.append(f"unknown key(s) in 'pr-evidence' JSON: {', '.join(unknown_keys)}")
        return None
    return data


def _check_non_placeholder_str(val: Any, label: str, min_len: int, errors: list[str]) -> str | None:
    if type(val) is not str:
        errors.append(f"{label} must be a string")
        return None
    cleaned = _collapse_ws(val)
    if not cleaned:
        errors.append(f"{label} must not be empty")
        return None
    if _normalize_phrase(cleaned) in PLACEHOLDER_PHRASES:
        errors.append(f"{label} contains placeholder text only ({cleaned!r})")
        return None
    if len(cleaned) < min_len:
        errors.append(f"{label} is too short ({len(cleaned)} chars, need >= {min_len})")
        return None
    return cleaned


def _check_proof_commands(data: dict[str, Any], errors: list[str]) -> None:
    entries = data.get("proof_commands")
    if type(entries) is not list or not entries:
        errors.append("'proof_commands' must be a non-empty array of {\"command\", \"result\"} objects")
        return
    for idx, entry in enumerate(entries):
        label = f"proof_commands[{idx}]"
        if type(entry) is not dict or set(entry.keys()) != {"command", "result"}:
            errors.append(f"{label} must be an object with exact keys 'command' and 'result'")
            continue
        _check_non_placeholder_str(entry["command"], f"{label}.command", 3, errors)
        result = _check_non_placeholder_str(entry["result"], f"{label}.result", 4, errors)
        if result is not None and not _has_concrete_result_token(result):
            errors.append(
                f"{label}.result lacks a concrete proof token "
                "(test count/status, exit 0, URL, or file/log path)"
            )


def _check_ui_evidence(data: dict[str, Any], ui_files: list[str], errors: list[str]) -> None:
    val = data.get("ui_evidence")
    if val is None:
        if ui_files:
            errors.append(
                "UI files changed without 'ui_evidence' object in 'pr-evidence' JSON: "
                + ", ".join(ui_files[:5])
            )
        return
    if type(val) is not dict or set(val.keys()) != {"status", "summary"}:
        errors.append("'ui_evidence' must be an object with exact keys 'status' and 'summary'")
        return
    status = val["status"]
    if type(status) is not str or status not in ALLOWED_UI_STATUSES:
        errors.append(
            f"'ui_evidence.status' must be one of {sorted(ALLOWED_UI_STATUSES)} (got {status!r})"
        )
        return
    if type(val["summary"]) is not str:
        errors.append("'ui_evidence.summary' must be a string")
        return
    if status == "not-applicable":
        if ui_files:
            errors.append(
                "'ui_evidence.status' cannot be 'not-applicable' when UI files changed: "
                + ", ".join(ui_files[:5])
            )
    else:
        _check_non_placeholder_str(val["summary"], "ui_evidence.summary", 10, errors)


def _check_motion_evidence(data: dict[str, Any], motion_files: list[str], errors: list[str]) -> None:
    val = data.get("motion_evidence")
    if val is None:
        if motion_files:
            errors.append(
                "motion/animation files changed without 'motion_evidence' object in 'pr-evidence' JSON: "
                + ", ".join(motion_files[:5])
            )
        return
    if type(val) is not dict or set(val.keys()) != {"status", "kind", "summary"}:
        errors.append("'motion_evidence' must be an object with exact keys 'status', 'kind', and 'summary'")
        return
    status, kind, summary = val["status"], val["kind"], val["summary"]
    if type(status) is not str or status not in ALLOWED_MOTION_STATUSES:
        errors.append(
            f"'motion_evidence.status' must be one of {sorted(ALLOWED_MOTION_STATUSES)} (got {status!r})"
        )
        return
    if type(kind) is not str:
        errors.append("'motion_evidence.kind' must be a string")
        return
    if type(summary) is not str:
        errors.append("'motion_evidence.summary' must be a string")
        return
    if status == "not-applicable":
        if kind != "none":
            errors.append("'motion_evidence.kind' must be 'none' when status is 'not-applicable'")
        if motion_files:
            errors.append(
                "'motion_evidence.status' cannot be 'not-applicable' when motion files changed: "
                + ", ".join(motion_files[:5])
            )
    elif status == "no-motion-change":
        if kind != "none":
            errors.append("'motion_evidence.kind' must be 'none' when status is 'no-motion-change'")
        _check_non_placeholder_str(summary, "motion_evidence.summary", 10, errors)
    else:
        if kind not in ALLOWED_MOTION_KINDS:
            errors.append(
                f"'motion_evidence.kind' must be one of {sorted(ALLOWED_MOTION_KINDS)} "
                f"when status is 'verified' (got {kind!r})"
            )
        _check_non_placeholder_str(summary, "motion_evidence.summary", 10, errors)


def _check_risk_gate(data: dict[str, Any], high_risk_files: list[str], errors: list[str]) -> None:
    if "risk_gate" not in data:
        errors.append("missing required 'risk_gate' field ('standard' or 'human-review-required')")
        return
    gate = data["risk_gate"]
    if type(gate) is not str or gate not in ALLOWED_RISK_GATES:
        errors.append(
            f"'risk_gate' must be one of {sorted(ALLOWED_RISK_GATES)} (got {gate!r})"
        )
        return
    if high_risk_files and gate != "human-review-required":
        errors.append(
            f"high-risk files changed; 'risk_gate' must be 'human-review-required' (got {gate!r}): "
            + ", ".join(high_risk_files[:5])
        )


def _parse_weakening_exceptions(data: dict[str, Any], errors: list[str]) -> set[str]:
    if "weakening_exceptions" not in data:
        errors.append("missing required 'weakening_exceptions' array")
        return set()
    entries = data["weakening_exceptions"]
    if type(entries) is not list:
        errors.append("'weakening_exceptions' must be an array of exact lowercase ASCII finding IDs")
        return set()
    declared: set[str] = set()
    for idx, item in enumerate(entries):
        if type(item) is not str or not FINDING_ID_RE.fullmatch(item):
            errors.append(
                f"weakening_exceptions[{idx}] invalid finding id {item!r} "
                "(must be an exact lowercase ASCII kebab-case finding ID)"
            )
            continue
        if item in declared:
            errors.append(f"duplicate finding id {item!r} in 'weakening_exceptions'")
            continue
        declared.add(item)
    return declared


def _scan_weakening_patterns(
    added_lines: list[tuple[str, int, str]],
    declared_ids: set[str],
    policy: Policy,
    errors: list[str],
    *,
    check_unexpected: bool,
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
                "(list its exact finding id in 'weakening_exceptions' and provide 'negative_control')"
            )
    if check_unexpected:
        found_ids = {finding["id"] for finding in findings}
        for extra_id in sorted(declared_ids - found_ids):
            errors.append(
                f"unexpected finding id '{extra_id}' in 'weakening_exceptions' "
                "(not present in detected weakening findings)"
            )
    return findings, unacknowledged


def _check_negative_control(
    data: dict[str, Any],
    verification_files: list[str],
    weakening_findings: list[dict[str, Any]],
    errors: list[str],
) -> None:
    val = data.get("negative_control")
    if val is None:
        if verification_files or weakening_findings:
            targets = ", ".join(verification_files[:5]) if verification_files else "added weakening pattern(s)"
            errors.append(
                "verification/test/CI/hook files or weakening patterns changed without "
                f"'negative_control' object in 'pr-evidence' JSON: {targets}"
            )
        return
    if type(val) is not dict or set(val.keys()) != {"command", "failed_as_expected", "observed_failure"}:
        errors.append(
            "'negative_control' must be an object with exact keys "
            "'command', 'failed_as_expected', and 'observed_failure'"
        )
        return
    _check_non_placeholder_str(val["command"], "negative_control.command", 3, errors)
    if type(val["failed_as_expected"]) is not bool or val["failed_as_expected"] is not True:
        errors.append("'negative_control.failed_as_expected' must be boolean true")
    observed = _check_non_placeholder_str(val["observed_failure"], "negative_control.observed_failure", 10, errors)
    if observed is not None and not CONCRETE_FAILURE_RE.search(observed):
        errors.append(
            "'negative_control.observed_failure' must describe an observed failure "
            "(e.g. exit 1, fail, error, rejected, refused, blocked, invalid, AssertionError)"
        )


def _unquote_git_path(token: str) -> str:
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        return token
    inner = token[1:-1]
    raw = bytearray()
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if ch != "\\" or i + 1 >= n:
            raw.extend(ch.encode("utf-8"))
            i += 1
            continue
        nxt = inner[i + 1]
        if nxt in GIT_ESCAPE_MAP:
            raw.extend(GIT_ESCAPE_MAP[nxt].encode("utf-8"))
            i += 2
        elif i + 3 < n and all(c in "01234567" for c in inner[i + 1 : i + 4]):
            raw.append(int(inner[i + 1 : i + 4], 8))
            i += 4
        else:
            raw.extend(nxt.encode("utf-8"))
            i += 2
    return raw.decode("utf-8", errors="strict")


def _scan_quoted_git_token(text: str, start: int) -> int:
    i = start + 1
    n = len(text)
    while i < n:
        if text[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return -1


def _strip_raw_prefix(path: str, prefix: str) -> str:
    if path == "/dev/null":
        return ""
    if path.startswith(prefix):
        return path[len(prefix) :]
    return ""


def _parse_diff_git_tokens(rest: str) -> tuple[str, str, str, str, bool]:
    if rest.startswith('"'):
        end1 = _scan_quoted_git_token(rest, 0)
        if end1 == -1 or end1 >= len(rest) or rest[end1] != " ":
            return "", "", "", "", True
        t1 = _unquote_git_path(rest[:end1])
        t2_raw = rest[end1 + 1 :]
        if t2_raw.startswith('"'):
            end2 = _scan_quoted_git_token(t2_raw, 0)
            if end2 != len(t2_raw):
                return "", "", "", "", True
            t2 = _unquote_git_path(t2_raw)
        else:
            t2 = t2_raw
        if t1.startswith("a/") and t2.startswith("b/"):
            p1, p2 = _strip_raw_prefix(t1, "a/"), _strip_raw_prefix(t2, "b/")
            return (t1, t2, p1, p2, True) if (p1 and p2) else ("", "", "", "", True)
        if t1 and t1 == t2:
            return t1, t2, t1, t2, False
        return "", "", "", "", True
    if rest.endswith('"') and rest.startswith("a/") and ' "b/' in rest:
        idx = rest.rfind(' "b/')
        t1 = rest[:idx]
        t2_raw = rest[idx + 1 :]
        end2 = _scan_quoted_git_token(t2_raw, 0)
        if end2 != len(t2_raw):
            return "", "", "", "", True
        t2 = _unquote_git_path(t2_raw)
        p1, p2 = _strip_raw_prefix(t1, "a/"), _strip_raw_prefix(t2, "b/")
        return (t1, t2, p1, p2, True) if (p1 and p2) else ("", "", "", "", True)
    if (len(rest) - 1) % 2 == 0:
        mid = (len(rest) - 1) // 2
        if rest[mid] == " ":
            left, right = rest[:mid], rest[mid + 1 :]
            if left.startswith("a/") and right.startswith("b/") and left[2:] == right[2:]:
                p1, p2 = _strip_raw_prefix(left, "a/"), _strip_raw_prefix(right, "b/")
                return (left, right, p1, p2, True) if (p1 and p2) else ("", "", "", "", True)
            if left and left == right:
                return left, right, left, right, False
    if rest.startswith("a/") and rest.count(" b/") == 1:
        t1, t2 = rest.split(" b/", 1)
        t2_pref = "b/" + t2
        p1, p2 = _strip_raw_prefix(t1, "a/"), _strip_raw_prefix(t2_pref, "b/")
        return (t1, t2_pref, p1, p2, True) if (p1 and p2) else ("", "", "", "", True)
    return "", "", "", "", True


def _parse_diff_git_raw_pair(rest: str) -> tuple[str, str]:
    _, _, r1, r2, _ = _parse_diff_git_tokens(rest)
    return r1, r2


def _matches_binary_pair(pair: str, exp_left: str, exp_right: str) -> bool:
    rem: str | None = None
    if pair.startswith(exp_left + " and "):
        rem = pair[len(exp_left) + 5 :]
    elif pair.startswith('"'):
        end1 = _scan_quoted_git_token(pair, 0)
        if end1 != -1 and _unquote_git_path(pair[:end1]) == exp_left and pair[end1 : end1 + 5] == " and ":
            rem = pair[end1 + 5 :]
    if rem is None:
        return False
    if rem == exp_right:
        return True
    if rem.startswith('"'):
        end2 = _scan_quoted_git_token(rem, 0)
        return end2 == len(rem) and _unquote_git_path(rem) == exp_right
    return False


def _parse_diff_git_header(rest: str) -> tuple[str, str]:
    r1, r2 = _parse_diff_git_raw_pair(rest)
    if not r1 or not r2:
        return "", ""
    norm_l = normalize_posix_path(r1)
    norm_r = normalize_posix_path(r2)
    if not norm_l or not norm_r:
        return "", ""
    return norm_l, norm_r


def _extract_raw_git_paths(diff_text: str) -> set[str]:
    paths: set[str] = set()
    rem_old = 0
    rem_new = 0
    for line in _split_lf_lines(diff_text):
        if rem_old > 0 or rem_new > 0:
            if line.startswith("+"):
                rem_new = max(0, rem_new - 1)
            elif line.startswith("-"):
                rem_old = max(0, rem_old - 1)
            elif line.startswith(" "):
                rem_old = max(0, rem_old - 1)
                rem_new = max(0, rem_new - 1)
            continue
        hdr = line.rstrip("\r")
        if hdr.startswith("diff --git "):
            r1, r2 = _parse_diff_git_raw_pair(hdr[len("diff --git ") :])
            if r1:
                paths.add(r1)
            if r2:
                paths.add(r2)
        elif hdr.startswith("@@ "):
            hunk_m = HUNK_RE.match(hdr)
            if hunk_m:
                rem_old = int(hunk_m.group(2)) if hunk_m.group(2) is not None else 1
                rem_new = int(hunk_m.group(4)) if hunk_m.group(4) is not None else 1
    return paths


def _parse_text_header_path(raw_header: str, prefix: str) -> str | None:
    raw_tok = _unquote_git_path(raw_header.split("\t", 1)[0].strip())
    if raw_tok == "/dev/null":
        return None
    if not raw_tok:
        raise ValueError(f"empty diff file header path: {raw_header!r}")
    stripped = raw_tok[len(prefix) :] if (prefix and raw_tok.startswith(prefix)) else raw_tok
    norm = normalize_posix_path(stripped)
    if not norm:
        raise ValueError(f"empty normalized diff path in header: {raw_header!r}")
    return norm


def _is_weakening_candidate(path: str, policy: Policy) -> bool:
    return not _is_doc_file(path) and any(matches_any(path, rule.paths) for rule in policy.weakening_rules)


def parse_diff_details(diff_text: str) -> tuple[list[str], list[tuple[str, int, str]], list[str]]:
    """Parse unified diff into (changed_files, added_lines, binary_files).

    Tracks hunk remaining old/new line counts so added content lines starting with header
    prefixes (e.g. `+++ `, `--- `, `diff --git `) cannot spoof headers or escape hunks,
    and parses `diff --git` headers so mode-only and binary changes keep their paths.
    """
    changed_files: list[str] = []
    seen_files: set[str] = set()
    binary_files: list[str] = []
    seen_binary: set[str] = set()
    added_lines: list[tuple[str, int, str]] = []
    current_file: str | None = None
    old_file: str | None = None
    hdr_left: str | None = None
    hdr_right: str | None = None
    norm_hdr_left: str | None = None
    norm_hdr_right: str | None = None
    is_prefixed = True
    binary_seen_for_stanza = False
    saw_text_headers = False
    stanza_pending = False
    saw_rename_or_copy = False
    pending_from_kind: str | None = None
    new_line_no = 0
    rem_old = 0
    rem_new = 0

    def _record_file(path: str) -> None:
        if path and path not in seen_files:
            seen_files.add(path)
            changed_files.append(path)

    def _record_binary(path: str | None) -> None:
        if path and path not in seen_binary:
            seen_binary.add(path)
            binary_files.append(path)

    def _flush_stanza() -> None:
        nonlocal stanza_pending, pending_from_kind
        if pending_from_kind is not None:
            raise ValueError(f"incomplete {pending_from_kind} header without matching target")
        if stanza_pending:
            if old_file:
                _record_file(old_file)
            if current_file:
                _record_file(current_file)
            stanza_pending = False

    for line in _split_lf_lines(diff_text):
        if rem_old > 0 or rem_new > 0:
            if line.startswith("+"):
                if current_file is None:
                    raise ValueError("added hunk line with no destination file")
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
            _flush_stanza()
            hl, hr, rl, rr, pref = _parse_diff_git_tokens(hdr[len("diff --git ") :])
            norm_l = normalize_posix_path(rl) if rl else ""
            norm_r = normalize_posix_path(rr) if rr else ""
            if not norm_l or not norm_r:
                raise ValueError(f"unsupported or unparseable diff header: {hdr!r}")
            hdr_left = hl
            hdr_right = hr
            norm_hdr_left = norm_l
            norm_hdr_right = norm_r
            is_prefixed = pref
            old_file = norm_l
            current_file = norm_r
            binary_seen_for_stanza = False
            saw_text_headers = False
            saw_rename_or_copy = False
            pending_from_kind = None
            stanza_pending = True
        elif hdr.startswith(("rename from ", "copy from ")):
            kind = "rename" if hdr.startswith("rename ") else "copy"
            if pending_from_kind is not None or saw_text_headers or binary_seen_for_stanza:
                raise ValueError(f"unexpected {kind} from header: {hdr!r}")
            raw_from = _unquote_git_path(hdr.split(" ", 2)[2])
            norm_from = normalize_posix_path(raw_from)
            if not norm_from:
                raise ValueError(f"empty rename/copy path: {hdr!r}")
            if norm_hdr_left is not None and norm_from != norm_hdr_left:
                if (
                    is_prefixed
                    and not saw_rename_or_copy
                    and hdr_left is not None
                    and hdr_right is not None
                    and normalize_posix_path(hdr_left) == norm_from
                ):
                    lit_l = normalize_posix_path(hdr_left)
                    lit_r = normalize_posix_path(hdr_right)
                    if not lit_l or not lit_r:
                        raise ValueError(f"empty normalized prefixless diff header: {hdr_left!r} -> {hdr_right!r}")
                    is_prefixed = False
                    norm_hdr_left = lit_l
                    norm_hdr_right = lit_r
                    old_file = lit_l
                    current_file = lit_r
                else:
                    raise ValueError(f"conflicting rename/copy source {hdr!r} for diff header {hdr_left!r}")
            hdr_left = ("a/" + raw_from) if is_prefixed else raw_from
            norm_hdr_left = norm_from
            old_file = norm_from
            saw_rename_or_copy = True
            pending_from_kind = kind
            if not stanza_pending:
                _record_file(old_file)
        elif hdr.startswith(("rename to ", "copy to ")):
            kind = "rename" if hdr.startswith("rename ") else "copy"
            if pending_from_kind != kind or saw_text_headers or binary_seen_for_stanza:
                raise ValueError(f"unexpected {kind} to header without matching {kind} from: {hdr!r}")
            raw_to = _unquote_git_path(hdr.split(" ", 2)[2])
            norm_to = normalize_posix_path(raw_to)
            if not norm_to:
                raise ValueError(f"empty rename/copy path: {hdr!r}")
            if norm_hdr_right is not None and norm_to != norm_hdr_right:
                raise ValueError(f"conflicting rename/copy target {hdr!r} for diff header {hdr_right!r}")
            hdr_right = ("b/" + raw_to) if is_prefixed else raw_to
            norm_hdr_right = norm_to
            current_file = norm_to
            saw_rename_or_copy = True
            pending_from_kind = None
            if not stanza_pending:
                _record_file(current_file)
        elif hdr.startswith("--- "):
            _flush_stanza()
            p_old = _parse_text_header_path(hdr[4:], "a/" if is_prefixed else "")
            if p_old is None and hdr_left is not None and (saw_rename_or_copy or norm_hdr_left != norm_hdr_right):
                raise ValueError(f"contradictory /dev/null --- header {hdr!r}")
            if norm_hdr_left is not None and p_old is not None and p_old != norm_hdr_left:
                raise ValueError(f"conflicting --- header {hdr!r} for diff header {hdr_left!r}")
            saw_text_headers = True
            if hdr_left is None:
                binary_seen_for_stanza = False
            old_file = p_old
            if old_file:
                _record_file(old_file)
        elif hdr.startswith("+++ "):
            _flush_stanza()
            new_path = _parse_text_header_path(hdr[4:], "b/" if is_prefixed else "")
            if new_path is None and hdr_right is not None and (saw_rename_or_copy or norm_hdr_left != norm_hdr_right):
                raise ValueError(f"contradictory /dev/null +++ header {hdr!r}")
            if norm_hdr_right is not None and new_path is not None and new_path != norm_hdr_right:
                raise ValueError(f"conflicting +++ header {hdr!r} for diff header {hdr_right!r}")
            saw_text_headers = True
            current_file = new_path
            if new_path:
                _record_file(new_path)
            elif old_file:
                _record_file(old_file)
        elif (hdr.startswith("Binary files ") and hdr.endswith(" differ")) or hdr == "GIT binary patch":
            _flush_stanza()
            if binary_seen_for_stanza or saw_text_headers:
                raise ValueError(f"repeated or conflicting binary diff marker: {hdr!r}")
            if current_file is None and old_file is None:
                raise ValueError(f"binary diff marker without file header: {hdr!r}")
            if hdr.startswith("Binary files "):
                if hdr_left is None or hdr_right is None:
                    raise ValueError(f"binary diff marker without diff header: {hdr!r}")
                pair = hdr[len("Binary files ") : -len(" differ")]
                allow_devnull = (not saw_rename_or_copy) and (norm_hdr_left == norm_hdr_right)
                expected_pairs: tuple[tuple[str, str], ...] = (
                    ((hdr_left, hdr_right), ("/dev/null", hdr_right), (hdr_left, "/dev/null"))
                    if allow_devnull
                    else ((hdr_left, hdr_right),)
                )
                matched_pair = next(
                    ((el, er) for el, er in expected_pairs if _matches_binary_pair(pair, el, er)),
                    None,
                )
                if matched_pair is None:
                    raise ValueError(f"binary diff marker does not match file header: {hdr!r}")
                binary_target = norm_hdr_right if matched_pair[1] != "/dev/null" else norm_hdr_left
            else:
                binary_target = norm_hdr_right or norm_hdr_left or current_file or old_file
            binary_seen_for_stanza = True
            _record_binary(binary_target)
        elif hdr.startswith("@@ "):
            _flush_stanza()
            hunk_m = HUNK_RE.match(hdr)
            if hunk_m:
                rem_old = int(hunk_m.group(2)) if hunk_m.group(2) is not None else 1
                new_line_no = int(hunk_m.group(3))
                rem_new = int(hunk_m.group(4)) if hunk_m.group(4) is not None else 1
    _flush_stanza()
    return changed_files, added_lines, binary_files


def parse_unified_diff(diff_text: str) -> tuple[list[str], list[tuple[str, int, str]]]:
    """Parse unified diff into (changed_files, added_lines[(path, new_line_no, content)])."""
    changed_files, added_lines, _ = parse_diff_details(diff_text)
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


def _read_git_diff(
    repo: Path, base: str, head: str, policy: Policy
) -> tuple[list[str], list[tuple[str, int, str]], list[str]]:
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
    raw_files = [f for f in name_proc.stdout.decode("utf-8", errors="strict").split("\0") if f]
    pairs = [(raw, normalize_posix_path(raw)) for raw in raw_files]
    listed_files = [norm for _, norm in pairs if norm]
    candidate_pairs = [(raw, norm) for raw, norm in pairs if norm and _is_weakening_candidate(norm, policy)]
    if not candidate_pairs:
        return listed_files, [], []

    merged: list[str] = []
    seen: set[str] = set()
    for f in listed_files:
        if f and f not in seen:
            seen.add(f)
            merged.append(f)
    added_lines: list[tuple[str, int, str]] = []
    binary_files: list[str] = []
    seen_binary: set[str] = set()
    inspected_raw: set[str] = set()

    for i in range(0, len(candidate_pairs), GIT_DIFF_CHUNK_SIZE):
        chunk = candidate_pairs[i : i + GIT_DIFF_CHUNK_SIZE]
        diff_proc = subprocess.run(
            [
                "git",
                "--literal-pathspecs",
                "diff",
                "--unified=0",
                "--no-renames",
                "--no-ext-diff",
                "--no-textconv",
                "--text",
                "--src-prefix=a/",
                "--dst-prefix=b/",
                rev_range,
                "--",
                *[raw for raw, _ in chunk],
            ],
            cwd=repo,
            check=False,
            capture_output=True,
            text=False,
            shell=False,
        )
        if diff_proc.returncode != 0:
            err_msg = diff_proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"git diff failed: {err_msg}")
        decoded_diff = diff_proc.stdout.decode("utf-8", errors="strict")
        inspected_raw.update(_extract_raw_git_paths(decoded_diff))
        parsed_files, chunk_added, chunk_binary = parse_diff_details(decoded_diff)
        for f in parsed_files:
            if f and f not in seen:
                seen.add(f)
                merged.append(f)
        added_lines.extend(chunk_added)
        for bf in chunk_binary:
            if bf and bf not in seen_binary:
                seen_binary.add(bf)
                binary_files.append(bf)
    for raw, _ in candidate_pairs:
        if raw not in inspected_raw:
            raise RuntimeError(f"failed to inspect git diff for weakening-covered file: {raw!r}")
    return merged, added_lines, binary_files


def evaluate_pr(
    pr_body: str,
    changed_files: list[str],
    added_lines: list[tuple[str, int, str]],
    policy: Policy,
    *,
    binary_files: list[str] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    pr_body = pr_body.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")

    norm_files = [normalize_posix_path(f) for f in changed_files if f.strip()]
    code_files = [f for f in norm_files if not _is_doc_file(f)]
    ui_files = [f for f in code_files if matches_any(f, policy.ui_paths)]
    motion_files = [f for f in code_files if matches_any(f, policy.motion_paths)]
    verification_files = [f for f in norm_files if matches_any(f, policy.verification_paths)]
    high_risk_files = [f for f in norm_files if matches_any(f, policy.high_risk_paths)]
    risk_tier = "high-risk-human-gate" if high_risk_files else "standard"

    for bf in binary_files or []:
        if _is_weakening_candidate(bf, policy):
            errors.append(
                f"uninspected binary diff on weakening-covered file: {bf} "
                "(re-generate diff with text hunks or use --base/--head)"
            )

    blocks, unclosed, placement_errors = _extract_pr_evidence_blocks(pr_body)
    data: dict[str, Any] | None = None
    if placement_errors:
        errors.extend(placement_errors)
    if unclosed:
        errors.append("unclosed 'pr-evidence' fenced block")
    elif not blocks:
        if not placement_errors:
            errors.append("missing 'pr-evidence' fenced JSON block (schema 'pr-evidence-1')")
    elif len(blocks) > 1:
        errors.append(f"duplicate 'pr-evidence' fenced JSON blocks found ({len(blocks)}; keep exactly one)")
    elif not placement_errors:
        data = _parse_evidence_json(blocks[0], errors)

    declared_ids = _parse_weakening_exceptions(data, errors) if data is not None else set()
    weakening_findings, unacknowledged = _scan_weakening_patterns(
        added_lines, declared_ids, policy, errors, check_unexpected=data is not None
    )
    if data is not None:
        _check_proof_commands(data, errors)
        _check_ui_evidence(data, ui_files, errors)
        _check_motion_evidence(data, motion_files, errors)
        _check_risk_gate(data, high_risk_files, errors)
        _check_negative_control(data, verification_files, weakening_findings, errors)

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


def plain(text: str) -> str:
    """Show control, format and line-separator characters as \\uXXXX: file names and the PR body are the
    contributor's, and must not add lines to the output or drive a terminal."""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} and c not in "\u200c\u200d" else c for c in text)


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
        print(f"check-pr-evidence error: {plain(str(exc))}", file=sys.stderr)
        return 2

    if args.pr_body_file is not None:
        try:
            pr_body = args.pr_body_file.read_bytes().decode("utf-8", errors="strict")
        except (OSError, ValueError) as exc:
            print(f"check-pr-evidence error: cannot read PR body file: {plain(str(exc))}", file=sys.stderr)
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
    binary_files: list[str] = []
    if args.diff_file is not None:
        try:
            changed_files, added_lines, binary_files = parse_diff_details(
                args.diff_file.read_bytes().decode("utf-8", errors="strict")
            )
        except (OSError, ValueError) as exc:
            print(f"check-pr-evidence error: cannot read diff file: {plain(str(exc))}", file=sys.stderr)
            return 2
    elif args.base and args.head:
        try:
            changed_files, added_lines, binary_files = _read_git_diff(args.repo, args.base, args.head, policy)
        except (ValueError, RuntimeError, OSError) as exc:
            print(f"check-pr-evidence error: {plain(str(exc))}", file=sys.stderr)
            return 2
    else:
        print("check-pr-evidence error: provide --diff-file or both --base and --head", file=sys.stderr)
        return 2

    result = evaluate_pr(pr_body, changed_files, added_lines, policy, binary_files=binary_files)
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
            print(f"ERROR: {plain(err)}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
