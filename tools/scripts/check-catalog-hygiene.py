#!/usr/bin/env python3
"""Deterministic catalog hygiene guard for mneves75/skills. Python 3.11+, stdlib only.

Checks:
  1. Every root skill directory under skills/ has a valid SKILL.md under 500 lines, unique
     frontmatter keys, and a non-empty description (error > 350 chars; warning > 220 chars).
  2. Every root skill is listed in README.md, HOWTO.md, AGENTS.md, docs/skill-ledger.md,
     and has its own explicit Route cell (`| `<name>` |`) in docs/skill-routing.md.
  3. Relative Markdown links (inline and reference-style) inside skills/*/SKILL.md and
     skills/*/references/**/*.md resolve to existing files/directories within the repository
     (ignoring fenced code blocks and external/anchor URLs).
  4. References stay one level deep from SKILL.md: every shipped file under
     skills/<name>/references/ is linked directly from SKILL.md, and files under references/
     do not link to sibling or nested references, except bare-basename references inside
     skills/security-audit/references/ (byte-identical upstream exception documented in
     AGENTS.md).

Usage:
  python3 tools/scripts/check-catalog-hygiene.py [--root PATH] [--json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from frontmatter import parse_frontmatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MARKED_ESM = ROOT / "tools" / "node_modules" / "marked" / "lib" / "marked.esm.js"
MAX_SKILL_LINES = 500
WARN_DESC_CHARS = 220
MAX_DESC_CHARS = 350
UPSTREAM_BARE_BASENAME_EXEMPT = frozenset({"security-audit"})
# mneves-mode names skills in backticks. Every kebab-case token must resolve to a root skill, a
# pstack skill, an optional-siblings.md row or this allowlist, so a private name fails closed.
ROUTER = "mneves-mode"
ROUTER_TOKEN_ALLOWLIST = frozenset({"pstack", "ship-staging", "ship-prod"})
ROUTER_MAX_BODY_BYTES = 10 * 1024
ROUTER_MAX_BODY_LINES = 160
ROUTER_MAX_PLAYBOOK_BYTES = 2560
ROUTER_MAX_TOTAL_BYTES = 30 * 1024
# Code-span scanning (see _router_spans): backtick runs, blank lines, and the next character
# that can change scanner state.
ROUTER_RUN_RE = re.compile(r"`+")
ROUTER_BLANK_RE = re.compile(r"(?=(\n[ \t]*\n))")
ROUTER_STOP_RE = re.compile(r"[\\`]")
# Path segments after a skill name that mean the span points into that skill's directory.
ROUTER_SKILL_SUBPATHS = frozenset({"", "SKILL.md", "references", "agents"})
ROUTER_PLACEHOLDER_RE = re.compile(r"[\W_]*|(?i:tbd|todo|tba|n/?a|none)")
ROUTER_TOKEN_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
ROUTER_YAML_TOKEN_RE = re.compile(r"\$([a-z][a-z0-9]*(?:-[a-z0-9]+)*)")
SIBLING_SOURCE_RE = re.compile(r"`[A-Za-z0-9][\w.-]*/(?!\.+`)[\w.-]+`|https://\S+")
SIBLING_ROW_RE = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|(.*)$", re.MULTILINE)

_MARKED_EXTRACT_JS = r"""
import { pathToFileURL } from "node:url";
const { marked } = await import(pathToFileURL(process.argv[1]).href);
const raw = await new Response(Bun.stdin.stream()).text();
const { text, citedOnly } = JSON.parse(raw);
const tokens = marked.lexer(text);
const hrefs = [];
const walk = (list) => {
  for (const t of list || []) {
    if ((t.type === "link" || t.type === "image") && typeof t.href === "string") hrefs.push(t.href);
    if (t.tokens) walk(t.tokens);
    if (t.items) for (const it of t.items) walk(it.tokens);
    if (t.header) for (const c of t.header) walk(c.tokens);
    if (t.rows) for (const r of t.rows) for (const c of r) walk(c.tokens);
  }
};
walk(tokens);
if (!citedOnly && tokens.links) {
  for (const v of Object.values(tokens.links)) {
    if (v && typeof v.href === "string") hrefs.push(v.href);
  }
}
process.stdout.write(JSON.stringify(hrefs));
""".strip()

_MARKED_BATCH_EXTRACT_JS = r"""
import { pathToFileURL } from "node:url";
const { marked } = await import(pathToFileURL(process.argv[1]).href);
const raw = await new Response(Bun.stdin.stream()).text();
const items = JSON.parse(raw);
const out = items.map(({ text, citedOnly }) => {
  const tokens = marked.lexer(text);
  const hrefs = [];
  const walk = (list) => {
    for (const t of list || []) {
      if ((t.type === "link" || t.type === "image") && typeof t.href === "string") hrefs.push(t.href);
      if (t.tokens) walk(t.tokens);
      if (t.items) for (const it of t.items) walk(it.tokens);
      if (t.header) for (const c of t.header) walk(c.tokens);
      if (t.rows) for (const r of t.rows) for (const c of r) walk(c.tokens);
    }
  };
  walk(tokens);
  if (!citedOnly && tokens.links) {
    for (const v of Object.values(tokens.links)) {
      if (v && typeof v.href === "string") hrefs.push(v.href);
    }
  }
  return hrefs;
});
process.stdout.write(JSON.stringify(out));
""".strip()

INLINE_SPLIT_RE = re.compile(r"\]\(")
REF_DEF_RE = re.compile(r"^\s*\[([^\]]+)\]:\s*(\S+)(?:\s+.*)?$", re.MULTILINE)
REF_USE_FULL_RE = re.compile(r"!?\[[^\]]*\]\[([^\]]*)\]")
REF_USE_SHORT_RE = re.compile(r"!?\[([^\]]+)\](?![(\[:])")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INDENT_CODE_RE = re.compile(r"^(?: {4}|\t)")


def _strip_inline_code(text: str) -> str:
    """Remove CommonMark inline code spans and neutralized backslash escapes."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in "\\`[]()!":
            out.append("  ")
            i += 2
            continue
        if ch == "`":
            j = i
            while j < n and text[j] == "`":
                j += 1
            ticks = text[i:j]
            close = text.find(ticks, j)
            while close != -1 and (
                (close > 0 and text[close - 1] == "`")
                or (close + len(ticks) < n and text[close + len(ticks)] == "`")
            ):
                close = text.find(ticks, close + 1)
            if close != -1:
                i = close + len(ticks)
                continue
            out.append(ticks)
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_line_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    out: list[str] = []
    pos = 0
    while pos < len(line):
        if in_comment:
            end = line.find("-->", pos)
            if end == -1:
                return "".join(out), True
            pos, in_comment = end + 3, False
        else:
            start = line.find("<!--", pos)
            if start == -1:
                out.append(line[pos:])
                break
            out.append(line[pos:start])
            pos, in_comment = start + 4, True
    return "".join(out), in_comment


def strip_fenced_code(text: str) -> str:
    out: list[str] = []
    fence_marker: str | None = None
    in_comment = False
    can_indent_code = True
    for line in text.splitlines():
        if fence_marker is not None:
            m = FENCE_RE.match(line)
            if m and m.group(1)[0] == fence_marker[0] and len(m.group(1)) >= len(fence_marker):
                fence_marker = None
            continue
        cleaned, in_comment = _strip_line_comments(line, in_comment)
        if not cleaned and in_comment:
            continue
        m = FENCE_RE.match(cleaned)
        if m:
            fence_marker = m.group(1)
            can_indent_code = False
            continue
        if can_indent_code and INDENT_CODE_RE.match(cleaned):
            continue
        out.append(cleaned)
        can_indent_code = not cleaned.strip()
    return "\n".join(out)


def _read_link_dest(prose: str, i: int) -> tuple[str, int] | None:
    n = len(prose)
    if i >= n:
        return None
    if prose[i] == "<":
        end = prose.find(">", i + 1)
        if end == -1 or "\n" in prose[i + 1 : end]:
            return None
        dest = prose[i + 1 : end].strip()
        return (dest, end + 1) if dest else None
    start, depth = i, 0
    while i < n and prose[i] not in " \t\r\n":
        if prose[i] == "(":
            depth += 1
        elif prose[i] == ")":
            if depth == 0:
                break
            depth -= 1
        i += 1
    dest = prose[start:i]
    return (dest, i) if dest else None


def _skip_link_title(prose: str, i: int) -> int | None:
    n = len(prose)
    if i >= n or prose[i] not in "\"'(":
        return i
    close = ")" if prose[i] == "(" else prose[i]
    i += 1
    while i < n and prose[i] != close:
        i += 2 if prose[i] == "\\" and i + 1 < n else 1
    return (i + 1) if i < n else None


def _parse_inline_link(prose: str, start: int) -> tuple[str, int] | None:
    """Parse destination and optional title after `](`, supporting balanced parens and escaped quotes."""
    n = len(prose)
    i = start
    while i < n and prose[i] in " \t":
        i += 1
    parsed = _read_link_dest(prose, i)
    if parsed is None:
        return None
    dest, i = parsed
    while i < n and prose[i] in " \t\r\n":
        i += 1
    after_title = _skip_link_title(prose, i)
    if after_title is None:
        return None
    i = after_title
    while i < n and prose[i] in " \t\r\n":
        i += 1
    return (dest, i + 1) if i < n and prose[i] == ")" else None


def _find_link_open(prose: str, close_idx: int, min_pos: int) -> int | None:
    depth = 0
    for i in range(close_idx - 1, min_pos - 1, -1):
        ch = prose[i]
        if ch == "\n":
            return None
        if ch == "]":
            depth += 1
        elif ch == "[":
            if depth == 0:
                return (i - 1) if i > min_pos and prose[i - 1] == "!" else i
            depth -= 1
    return None


def _scan_inline_links(prose: str) -> tuple[list[str], str]:
    links: list[str] = []
    kept: list[str] = []
    pos = 0
    for match in INLINE_SPLIT_RE.finditer(prose):
        if match.start() < pos:
            continue
        open_idx = _find_link_open(prose, match.start(), pos)
        if open_idx is None:
            continue
        parsed = _parse_inline_link(prose, match.end())
        if parsed is None:
            continue
        dest, end_pos = parsed
        kept.append(prose[pos:open_idx])
        kept.append(" ")
        pos = end_pos
        if _is_relative_target(dest):
            links.append(dest)
    kept.append(prose[pos:])
    return links, "".join(kept)


def _is_relative_target(target: str) -> bool:
    return bool(target) and not target.startswith("#") and not SCHEME_RE.match(target)


def _cited_ref_labels(body_without_defs: str) -> set[str]:
    labels: set[str] = set()
    for match in REF_USE_FULL_RE.finditer(body_without_defs):
        ref = match.group(1).strip()
        if ref:
            labels.add(ref.lower())
        else:
            # Collapsed reference `[label][]`
            full = match.group(0)
            inner = full[2 if full.startswith("!") else 1 : full.find("]")]
            if inner.strip():
                labels.add(inner.strip().lower())
    for match in REF_USE_SHORT_RE.finditer(body_without_defs):
        labels.add(match.group(1).strip().lower())
    return labels


def _extract_links_with_marked(text: str, *, cited_only: bool) -> list[str] | None:
    """Parse Markdown links via the repo's locked CommonMark lexer (`tools/node_modules/marked`)."""
    bun = shutil.which("bun")
    if not bun or not MARKED_ESM.is_file():
        return None
    proc = subprocess.run(
        [bun, "-e", _MARKED_EXTRACT_JS, str(MARKED_ESM)],
        input=json.dumps({"text": text, "citedOnly": cited_only}),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return [href for href in json.loads(proc.stdout) if _is_relative_target(href)]


def _extract_links_batch_with_marked(items: list[tuple[str, bool]]) -> list[list[str]] | None:
    """Batch-extract Markdown links via one Bun startup of locked `marked`."""
    if not items:
        return []
    bun = shutil.which("bun")
    if not bun or not MARKED_ESM.is_file():
        return None
    payload = [{"text": text, "citedOnly": cited_only} for text, cited_only in items]
    proc = subprocess.run(
        [bun, "-e", _MARKED_BATCH_EXTRACT_JS, str(MARKED_ESM)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    parsed = json.loads(proc.stdout)
    return [[href for href in row if _is_relative_target(href)] for row in parsed]


def extract_relative_links(text: str, *, cited_only: bool = False) -> list[str]:
    parsed = _extract_links_with_marked(text, cited_only=cited_only)
    if parsed is not None:
        return parsed

    clean = HTML_COMMENT_RE.sub("", strip_fenced_code(text))
    prose = _strip_inline_code(REF_DEF_RE.sub("", clean))
    links, prose_without_inline = _scan_inline_links(prose)

    defs: list[tuple[str, str]] = []
    for match in REF_DEF_RE.finditer(clean):
        label = match.group(1).strip().lower()
        target = match.group(2).strip().strip("<>")
        if _is_relative_target(target):
            defs.append((label, target))

    if not defs:
        return links
    if not cited_only:
        return links + [target for _, target in defs]

    cited = _cited_ref_labels(prose_without_inline)
    return links + [target for label, target in defs if label in cited]


def _resolve_link(base_dir: Path, link: str, root: Path) -> Path | None:
    rel_path = link.split("#", 1)[0]
    if not rel_path:
        return None
    target = (base_dir / rel_path).resolve()
    if not target.is_relative_to(root) or not target.exists():
        return None
    return target


def _check_skill_metadata(name: str, text: str, errors: list[str], warnings: list[str]) -> dict:
    line_count = len(text.splitlines())
    fm, fm_errs = parse_frontmatter(text)
    for err in fm_errs:
        errors.append(f"skills/{name}/SKILL.md: {err}")

    if fm.get("name") != name:
        errors.append(f"skills/{name}/SKILL.md: frontmatter name {fm.get('name')!r} != directory {name!r}")

    desc = fm.get("description", "")
    desc_len = len(desc)
    if desc_len < 20:
        errors.append(f"skills/{name}/SKILL.md: description too short ({desc_len} chars)")
    elif desc_len > MAX_DESC_CHARS:
        errors.append(f"skills/{name}/SKILL.md: description exceeds {MAX_DESC_CHARS} chars ({desc_len})")
    elif desc_len > WARN_DESC_CHARS:
        warnings.append(f"skills/{name}/SKILL.md: description is {desc_len} chars (recommended <= {WARN_DESC_CHARS})")

    if line_count >= MAX_SKILL_LINES:
        errors.append(f"skills/{name}/SKILL.md: {line_count} lines (must be < {MAX_SKILL_LINES})")

    return {"name": name, "lines": line_count, "description_chars": desc_len}


def _check_references(
    name: str,
    sdir: Path,
    root: Path,
    linked_from_skill: set[Path],
    errors: list[str],
    link_cache: dict[tuple[str, bool], list[str]] | None = None,
) -> None:
    refs_dir = sdir / "references"
    if not refs_dir.is_dir():
        return
    refs_resolved = refs_dir.resolve()
    for ref_file in sorted(refs_dir.rglob("*.md")):
        ref_resolved = ref_file.resolve()
        rel_ref = ref_file.relative_to(sdir).as_posix()
        if ref_resolved not in linked_from_skill:
            errors.append(
                f"skills/{name}/{rel_ref}: unlinked reference file "
                "(every reference must be linked directly from SKILL.md)"
            )
        ref_text = ref_file.read_text(encoding="utf-8")
        links = (
            link_cache[(ref_text, False)]
            if link_cache is not None and (ref_text, False) in link_cache
            else extract_relative_links(ref_text)
        )
        for link in links:
            rel_path = link.split("#", 1)[0]
            if not rel_path:
                continue
            target = _resolve_link(ref_file.parent, link, root)
            if target is None:
                errors.append(f"skills/{name}/{rel_ref}: broken relative link {link!r}")
                continue
            if target.is_relative_to(refs_resolved) and target != ref_resolved:
                is_bare_basename = "/" not in rel_path and "\\" not in rel_path
                if name in UPSTREAM_BARE_BASENAME_EXEMPT and is_bare_basename:
                    continue
                errors.append(
                    f"skills/{name}/{rel_ref}: reference-to-reference link {link!r} "
                    "(references must be linked 1 level deep from SKILL.md only)"
                )


def _check_skill_dir(
    sdir: Path,
    root: Path,
    errors: list[str],
    warnings: list[str],
    link_cache: dict[tuple[str, bool], list[str]] | None = None,
) -> dict | None:
    name = sdir.name
    skill_md = sdir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{name}: missing SKILL.md")
        return None

    text = skill_md.read_text(encoding="utf-8")
    stat = _check_skill_metadata(name, text, errors, warnings)

    all_links = (
        link_cache[(text, False)]
        if link_cache is not None and (text, False) in link_cache
        else extract_relative_links(text, cited_only=False)
    )
    cited_links = (
        link_cache[(text, True)]
        if link_cache is not None and (text, True) in link_cache
        else extract_relative_links(text, cited_only=True)
    )
    linked_targets: set[Path] = set()
    for link in all_links:
        rel_path = link.split("#", 1)[0]
        if not rel_path:
            continue
        if _resolve_link(sdir, link, root) is None:
            errors.append(f"skills/{name}/SKILL.md: broken relative link {link!r}")
    for link in cited_links:
        target = _resolve_link(sdir, link, root)
        if target is not None:
            linked_targets.add(target)

    _check_references(name, sdir, root, linked_targets, errors, link_cache)
    return stat


def _check_index_docs(root: Path, skill_names: list[str], errors: list[str]) -> None:
    doc_files = (
        ("README.md", "plain"),
        ("HOWTO.md", "plain"),
        ("AGENTS.md", "plain"),
        ("docs/skill-ledger.md", "plain"),
        ("docs/skill-routing.md", "routing_table"),
    )
    for rel_doc, mode in doc_files:
        doc_path = root / rel_doc
        if not doc_path.is_file():
            errors.append(f"missing required index doc: {rel_doc}")
            continue
        content = doc_path.read_text(encoding="utf-8")
        for name in skill_names:
            if mode == "routing_table":
                if not re.search(rf"\|\s*`{re.escape(name)}`\s*\|", content):
                    errors.append(f"{rel_doc}: missing dedicated Route table row for `{name}`")
            elif not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])", content):
                errors.append(f"{rel_doc}: missing root skill `{name}`")


def _router_word_name(word: str) -> str:
    """The skill one span word names: `plugin:name`, `skills/name/...`, `name/SKILL.md`, `name/`."""
    word = word.rsplit(":", 1)[-1]
    parts = word.split("/")
    if "skills" in parts[:-1]:
        return parts[parts.index("skills") + 1]
    if len(parts) > 1 and parts[1] in ROUTER_SKILL_SUBPATHS:
        return parts[0]
    return word


def _router_spans(text: str) -> list[str]:
    """Code-span contents, CommonMark inline rules, scanned left to right in linear time.

    Outside a span a backslash escapes the next character; a span opens on a backtick run and
    closes on the next maximal run of the same length, and backslashes inside it are literal. A
    span may cross a line break but not a blank line. A run with no closer is text. Openers only
    move right, so one forward pointer per run length finds the next closer and one more finds
    the next blank line; neither moves back (a lazy regular expression rescans the paragraph for
    each unclosed run, which is quadratic)."""
    closers: dict[int, list[int]] = {}
    for m in ROUTER_RUN_RE.finditer(text):
        closers.setdefault(len(m[0]), []).append(m.start())
    nxt: dict[int, int] = {}
    blanks = [(m.start(), m.start() + len(m[1])) for m in ROUTER_BLANK_RE.finditer(text)]
    b = 0
    spans: list[str] = []
    i = 0
    while m := ROUTER_STOP_RE.search(text, i):
        i = m.start()
        if text[i] == "\\":
            i += 2
            continue
        end = ROUTER_RUN_RE.match(text, i).end()
        # A run right after an escaped backtick is shorter than its maximal run, so it may have
        # no closers of its own length.
        same = closers.get(end - i, [])
        k = nxt.get(end - i, 0)
        while k < len(same) and same[k] < end:
            k += 1
        nxt[end - i] = k
        if k < len(same):
            close = same[k]
            # Blank-line ends grow with their starts, so the first blank after the opener decides.
            while b < len(blanks) and blanks[b][0] < end:
                b += 1
            if b == len(blanks) or blanks[b][1] > close:
                spans.append(text[end:close])
                i = close + (end - i)
                continue
        i = end
    return spans


def _router_span_names(content: str) -> set[str]:
    """Skill-shaped names a code span shows a reader. A multi-word span names a skill only as a
    `/name` or `$name` command; other multi-word spans are shell commands or prose."""
    text = " ".join(content.split()).strip("\"'()[]<>").rstrip(".,:;").strip("\"'()")
    words = text.split(" ")
    if text[:1] in "/$":
        name = _router_word_name(words[0][1:])
    elif len(words) == 1:
        name = _router_word_name(words[0])
    else:
        return set()
    return {name} if ROUTER_TOKEN_RE.fullmatch(name) else set()


def _router_known(root: Path, rdir: Path, skill_names: list[str], files: set[Path], errors: list[str]) -> set[str]:
    known = set(skill_names) | ROUTER_TOKEN_ALLOWLIST
    pstack = root / "collections" / "pstack" / "skills"
    if pstack.is_dir():
        known |= {p.name for p in pstack.iterdir() if (p / "SKILL.md").is_file()}
    siblings = rdir / "references" / "optional-siblings.md"
    if siblings in files:
        for name, rest in SIBLING_ROW_RE.findall(siblings.read_text(encoding="utf-8")):
            cells = [c.strip() for c in rest.split("|")]
            if len(cells) < 3 or not SIBLING_SOURCE_RE.search(cells[0]) or ROUTER_PLACEHOLDER_RE.fullmatch(cells[2]):
                errors.append(
                    f"skills/{ROUTER}/references/optional-siblings.md: `{name}` needs a public source "
                    "(`owner/repo` or an https URL) and a fallback"
                )
            known.add(name)
    return known


def _check_router(root: Path, skill_names: list[str], errors: list[str]) -> None:
    rdir = root / "skills" / ROUTER
    if not rdir.is_dir():
        return
    # Classify first: only regular files are ever read, so nothing is followed out of the skill.
    files: set[Path] = set()
    for p in sorted(rdir.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            errors.append(f"{rel}: symlink in the router skill (ship regular files only)")
        elif p.is_file():
            files.add(p)
    known = _router_known(root, rdir, skill_names, files, errors)
    total = sum(p.stat().st_size for p in files)
    if total > ROUTER_MAX_TOTAL_BYTES:
        errors.append(f"skills/{ROUTER}: SKILL.md plus references over {ROUTER_MAX_TOTAL_BYTES} bytes ({total})")
    refs = sorted(p for p in files if p.is_relative_to(rdir / "references") and p.suffix in {".md", ".txt"})
    for path in [p for p in [rdir / "SKILL.md", *refs] if p in files]:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        size = len(text.encode("utf-8"))
        if path.name == "SKILL.md" and (size > ROUTER_MAX_BODY_BYTES or len(text.splitlines()) > ROUTER_MAX_BODY_LINES):
            errors.append(f"{rel}: router SKILL.md over {ROUTER_MAX_BODY_BYTES} bytes or {ROUTER_MAX_BODY_LINES} lines")
        if path.name.startswith("playbook-") and size > ROUTER_MAX_PLAYBOOK_BYTES:
            errors.append(f"{rel}: playbook over {ROUTER_MAX_PLAYBOOK_BYTES} bytes ({size})")
        names = set().union(*(_router_span_names(span) for span in _router_spans(text)))
        for token in sorted(names - known):
            errors.append(f"{rel}: unknown skill token `{token}` (add an optional-siblings.md row or drop it)")
    yaml_path = rdir / "agents" / "openai.yaml"
    if yaml_path in files:
        for token in sorted(set(ROUTER_YAML_TOKEN_RE.findall(yaml_path.read_text(encoding="utf-8"))) - known):
            errors.append(f"skills/{ROUTER}/agents/openai.yaml: unknown skill token `${token}`")


def check_repo(root: Path) -> dict:
    root = root.resolve()
    skills_dir = root / "skills"
    errors: list[str] = []
    warnings: list[str] = []
    skill_stats: list[dict] = []

    if not skills_dir.is_dir():
        return {
            "ok": False,
            "root_skill_count": 0,
            "total_description_chars": 0,
            "total_skill_lines": 0,
            "errors": [f"missing skills directory: {skills_dir}"],
            "warnings": [],
            "skills": [],
        }

    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("no skill directories found under skills/")

    batch_items: list[tuple[str, bool]] = []
    seen_items: set[tuple[str, bool]] = set()
    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        if skill_md.is_file():
            text = skill_md.read_text(encoding="utf-8")
            for key in ((text, False), (text, True)):
                if key not in seen_items:
                    seen_items.add(key)
                    batch_items.append(key)
        refs_dir = sdir / "references"
        if refs_dir.is_dir():
            for ref_file in sorted(refs_dir.rglob("*.md")):
                key = (ref_file.read_text(encoding="utf-8"), False)
                if key not in seen_items:
                    seen_items.add(key)
                    batch_items.append(key)
    batch_results = _extract_links_batch_with_marked(batch_items)
    link_cache: dict[tuple[str, bool], list[str]] | None = (
        dict(zip(batch_items, batch_results, strict=True))
        if batch_results is not None
        else None
    )

    skill_names: list[str] = []
    for sdir in skill_dirs:
        skill_names.append(sdir.name)
        stat = _check_skill_dir(sdir, root, errors, warnings, link_cache)
        if stat is not None:
            skill_stats.append(stat)

    _check_index_docs(root, skill_names, errors)
    _check_router(root, skill_names, errors)

    return {
        "ok": not errors,
        "root_skill_count": len(skill_names),
        "total_description_chars": sum(s["description_chars"] for s in skill_stats),
        "total_skill_lines": sum(s["lines"] for s in skill_stats),
        "errors": errors,
        "warnings": warnings,
        "skills": skill_stats,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check catalog hygiene invariants for skills/.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    result = check_repo(args.root)
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        status = "OK" if result["ok"] else "FAIL"
        print(
            f"catalog-hygiene {status}: {result['root_skill_count']} root skills, "
            f"{result['total_description_chars']} description chars, "
            f"{result['total_skill_lines']} SKILL.md lines, "
            f"{len(result['warnings'])} warning(s), {len(result['errors'])} error(s)"
        )
        for w in result["warnings"]:
            print(f"WARN: {w}")
        for e in result["errors"]:
            print(f"ERROR: {e}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
