"""Shared Claude and Codex headless CLI helpers for eval scripts.

Python 3.11+, standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess


def _to_text(chunk: str | bytes | None) -> str:
    if isinstance(chunk, bytes):
        return chunk.decode("utf-8", errors="replace")
    return chunk or ""


def tool_use(events: str) -> list[str]:
    """Item types in a Codex --json event stream other than messages, reasoning, or warnings."""
    seen: list[str] = []
    for line in events.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        item = event.get("item") if isinstance(event, dict) else None
        if not isinstance(item, dict):
            continue
        kind = str(item.get("type", "unknown"))
        if kind in ("agent_message", "reasoning"):
            continue
        # Non-fatal Codex CLI diagnostics (e.g. project_doc_max_bytes warnings) are not tool calls.
        if kind == "error" and item.get("severity") == "warning":
            continue
        if kind not in seen:
            seen.append(kind)
    return seen


def ask_claude(
    cmd: list[str],
    prompt: str,
    work: Path,
    *,
    model: str,
    effort: str,
    timeout: float,
    schema: dict,
) -> tuple[int, str, dict | None, list[str]]:
    """Run Claude non-interactively with structured output and preserve diagnostics on error."""
    argv = [
        *cmd, "--safe-mode", "--setting-sources", "user", "--strict-mcp-config",
        "--disallowedTools", "mcp__*", "--print", "--no-session-persistence",
        "--output-format", "json", "--json-schema", json.dumps(schema), "--tools", "",
        "--model", model, "--effort", effort,
    ]
    try:
        p = subprocess.run(
            argv, cwd=work, input=prompt, capture_output=True, text=True, timeout=timeout,
        )
        code, stdout, stderr = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as exc:
        stdout = _to_text(exc.stdout)
        stderr = _to_text(exc.stderr)
        raw = f"{stdout}\n--- stderr tail ---\n{stderr[-2000:]}\ntimed out after {exc.timeout} seconds"
        return -1, raw, None, []

    answer: dict | None = None
    parse_note = ""
    if code == 0:
        try:
            parsed = json.loads(stdout)
        except ValueError as exc:
            parsed = None
            parse_note = f"\n--- parse error ---\n{exc!r}"
        if (
            isinstance(parsed, dict)
            and parsed.get("is_error") is False
            and isinstance(parsed.get("structured_output"), dict)
        ):
            answer = parsed["structured_output"]
    raw = stdout + parse_note + "\n--- stderr tail ---\n" + stderr[-2000:]
    return code, raw, answer, []


def ask_codex(
    cmd: list[str],
    prompt: str,
    work: Path,
    *,
    model: str,
    effort: str,
    timeout: float,
    schema: dict,
) -> tuple[int, str, dict | None, list[str]]:
    """Run Codex read-only with shell disabled, project docs suppressed, and tool-use detection."""
    schema_path, out_path = work / "schema.json", work / "answer.json"
    schema_path.write_text(json.dumps(schema), encoding="utf-8")
    out_path.unlink(missing_ok=True)
    argv = [
        *cmd, "exec", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
        "--ephemeral", "-s", "read-only", "--disable", "shell_tool", "--json",
        "-m", model, "-c", f"model_reasoning_effort={effort}",
        "-c", "project_doc_max_bytes=0",
        "-C", str(work), "--output-schema", str(schema_path), "-o", str(out_path), "-",
    ]
    try:
        p = subprocess.run(
            argv, cwd=work, input=prompt, capture_output=True, text=True, timeout=timeout,
        )
        code, events, stderr = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as exc:
        events = _to_text(exc.stdout)
        code, stderr = -1, f"timed out after {exc.timeout} seconds"
    used = tool_use(events)
    try:
        final = out_path.read_text(encoding="utf-8")
        parsed = json.loads(final)
    except (OSError, ValueError) as exc:  # missing, a directory, not UTF-8, not JSON
        final, parsed = f"unreadable answer: {exc!r}", None
    answer = parsed if code == 0 and not used and isinstance(parsed, dict) else None
    raw = events + "\n--- answer (-o) ---\n" + final + "\n--- stderr tail ---\n" + stderr[-2000:]
    return code, raw, answer, used
