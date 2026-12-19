#!/usr/bin/env python3
"""Portable Claude Code PreToolUse hook for path-triggered skill/rule injection and ask gates.

Python 3.11+, standard library only. Single-file standalone script.

Reads a PreToolUse JSON payload from stdin (or --input-file). For Edit, Write,
MultiEdit, and NotebookEdit calls targeting a file inside the repository, it
evaluates `.claude/skill-triggers.json` (schema `skill-triggers-1`):
  - If any `ask` rule matches: emits `permissionDecision: "ask"` with combined
    `permissionDecisionReason` and `additionalContext`.
  - Else if any `inject` rule matches: emits `additionalContext` only.
  - Otherwise (other tool, out-of-repo path, or no match): prints nothing and exits 0.

Malformed JSON or missing config fails open (exit 0 with a brief stderr warning)
unless --strict is passed (exit 2).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

REQUIRED_SCHEMA = "skill-triggers-1"
FILE_PATH_TOOLS = frozenset({"Edit", "Write", "MultiEdit"})
NOTEBOOK_TOOLS = frozenset({"NotebookEdit"})


def _normalize_posix(raw: str) -> str:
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


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Compile a POSIX glob pattern supporting ** (zero or more segments), *, and ?."""
    norm = _normalize_posix(pattern)
    if not norm:
        return re.compile(r"^$")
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
    return re.compile("^" + "".join(regex_parts) + "$")


def match_glob(path: str, pattern: str) -> bool:
    return glob_to_regex(pattern).match(_normalize_posix(path)) is not None


def _resolve_repo_relative(raw_path: str, repo_root: Path) -> str | None:
    if not raw_path or "\x00" in raw_path:
        return None
    root = repo_root.resolve()
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        resolved = candidate.resolve()
        rel = resolved.relative_to(root)
    except (OSError, ValueError):
        return None
    posix = rel.as_posix()
    return "" if posix == "." else posix


def _extract_target_path(payload: dict[str, Any]) -> str | None:
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_name, str) or not isinstance(tool_input, dict):
        return None
    if tool_name in FILE_PATH_TOOLS:
        val = tool_input.get("file_path")
        return val if isinstance(val, str) and val.strip() else None
    if tool_name in NOTEBOOK_TOOLS:
        val = tool_input.get("notebook_path")
        return val if isinstance(val, str) and val.strip() else None
    return None


def load_config(config_path: Path) -> dict[str, Any]:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != REQUIRED_SCHEMA:
        raise ValueError(f"config schema must be {REQUIRED_SCHEMA!r}")
    rules = data.get("rules")
    if not isinstance(rules, list):
        raise ValueError("config key 'rules' must be a list")
    for rule in rules:
        if (
            not isinstance(rule, dict)
            or not isinstance(rule.get("id"), str)
            or rule.get("action") not in ("inject", "ask")
            or not isinstance(rule.get("paths"), list)
            or not isinstance(rule.get("context"), str)
        ):
            raise ValueError(f"invalid rule entry: {rule!r}")
    return data


def evaluate_hook(payload: dict[str, Any], config: dict[str, Any], repo_root: Path) -> dict[str, Any] | None:
    raw_target = _extract_target_path(payload)
    if raw_target is None:
        return None
    rel_path = _resolve_repo_relative(raw_target, repo_root)
    if not rel_path:
        return None

    ask_reasons: list[str] = []
    contexts: list[str] = []
    for rule in config["rules"]:
        if not any(match_glob(rel_path, str(pat)) for pat in rule["paths"]):
            continue
        contexts.append(f"[{rule['id']}] {rule['context']}")
        if rule["action"] == "ask":
            reason = rule.get("reason")
            ask_reasons.append(str(reason) if isinstance(reason, str) and reason.strip() else rule["context"])

    if not contexts:
        return None

    output: dict[str, Any] = {
        "hookEventName": "PreToolUse",
        "additionalContext": "\n".join(contexts),
    }
    if ask_reasons:
        output["permissionDecision"] = "ask"
        output["permissionDecisionReason"] = " ".join(ask_reasons)
    return {"hookSpecificOutput": output}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Path-triggered JIT skill/rule hook for PreToolUse.")
    parser.add_argument("--config", type=Path, default=Path(".claude/skill-triggers.json"))
    parser.add_argument("--repo", type=Path, help="Repository root override (defaults to payload.cwd or cwd).")
    parser.add_argument("--input-file", type=Path, help="Read hook JSON payload from a file instead of stdin.")
    parser.add_argument("--strict", action="store_true", help="Exit 2 on malformed JSON or missing/invalid config.")
    args = parser.parse_args(argv)

    def _fail(msg: str) -> int:
        print(f"skill-route-hook: {msg}", file=sys.stderr)
        return 2 if args.strict else 0

    try:
        raw_input = args.input_file.read_text(encoding="utf-8") if args.input_file else sys.stdin.read()
        payload = json.loads(raw_input)
        if not isinstance(payload, dict):
            return _fail("input JSON must be an object")
    except (OSError, ValueError, RecursionError, json.JSONDecodeError) as exc:
        return _fail(f"invalid input JSON: {exc}")

    try:
        if not args.config.is_file():
            return _fail(f"config file not found: {args.config}")
        config = load_config(args.config)
    except (OSError, ValueError, RecursionError, json.JSONDecodeError) as exc:
        return _fail(f"invalid config: {exc}")

    if args.repo is not None:
        repo_root = args.repo
    elif isinstance(payload.get("cwd"), str) and payload["cwd"].strip():
        repo_root = Path(payload["cwd"])
    else:
        repo_root = Path(os.getcwd())

    result = evaluate_hook(payload, config, repo_root)
    if result is not None:
        print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
