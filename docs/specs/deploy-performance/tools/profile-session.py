#!/usr/bin/env python3
r"""Profile a Claude Code session transcript: where does wall time go?

Metadata only: timestamps, tool names, a coarse command class, skill-file reads, token usage.
Python 3.11+, standard library.

usage: profile-session.py SESSION.jsonl [--from REGEX]
  --from REGEX  window = first tool call whose input matches REGEX .. last tag push after it.
                The progress note used:
                '"skill": "mneves-ship-deploy"|mneves-ship-deploy/SKILL.md|release\.sh (staging|production|prod)|wrangler deploy|deploy\.sh [0-9]'

"""
import json, re, sys, datetime, collections, os

def ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))

CLASSES = [
    ("wait:sleep/poll", r"\bsleep\b|--watch|gh run watch|until |while .*sleep"),
    ("gh-ci", r"\bgh (run|pr checks|workflow|api .*actions)"),
    ("gh-other", r"\bgh\b"),
    ("deploy-cli", r"wrangler (deploy|versions|pages)|vercel|fly deploy|eas (build|submit|update)|xcodebuild .*archive|fastlane|release\.sh|deploy\.sh"),
    ("codex/council", r"codex|council|astra|gemini|claude -p|opencode|\bpi\b"),
    ("security-scan", r"gitleaks|semgrep|osv|npm audit|pnpm audit|trivy|grype|bandit|zizmor|actionlint"),
    ("test", r"\b(test|vitest|jest|pytest|playwright|bun test|go test|cargo test|xcodebuild test|run-tests)\b"),
    ("build/typecheck/lint", r"\b(build|tsc|typecheck|lint|biome|eslint|swift build|cargo build|next build|vite build)\b"),
    ("install", r"\b(install|ci|add)\b.*(npm|pnpm|bun|yarn|pip|uv)|(npm|pnpm|bun|yarn) (i|install|ci)\b"),
    ("curl/live-probe", r"\bcurl\b|agent-browser|playwright-cli|lighthouse"),
    ("git", r"^\s*(cd [^;&]+(&&|;)\s*)?git\b"),
    ("read/search", r"^\s*(cd [^;&]+(&&|;)\s*)?(cat|sed|head|tail|rg|grep|ls|find|wc|jq|stat)\b"),
]

def klass(cmd):
    for name, pat in CLASSES:
        if re.search(pat, cmd):
            return name
    return "bash-other"

def main():
    path = sys.argv[1]
    start_re = None
    if "--from" in sys.argv:
        start_re = re.compile(sys.argv[sys.argv.index("--from") + 1], re.I)
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    rows = [r for r in rows if r.get("timestamp") and r.get("type") in ("user", "assistant")]
    if start_re:
        # Anchor on tool events, not prose: start at the first deploy-skill load or deploy command,
        # end at the last tag push. Prose matches the injected CLAUDE.md in every first message.
        def tool_text(r):
            c = r.get("message", {}).get("content")
            if r["type"] != "assistant" or not isinstance(c, list):
                return ""
            return " ".join(json.dumps(x.get("input", {})) for x in c if isinstance(x, dict) and x.get("type") == "tool_use")
        starts = [i for i, r in enumerate(rows) if start_re.search(tool_text(r))]
        ends = [i for i, r in enumerate(rows) if re.search(r"git push[^\n]*\bv\d+\.\d+\.\d+|git push --tags|deploy\.sh[^\n]*--tag", tool_text(r))]
        if not starts:
            print("no deploy tool events"); return
        a = starts[0]; b = max([e for e in ends if e >= a] or [len(rows) - 1])
        rows = rows[a:b + 2]
    if not rows:
        print("no rows"); return
    t0, t1 = ts(rows[0]["timestamp"]), ts(rows[-1]["timestamp"])
    pending = {}  # tool_use_id -> (start, class)
    tool_time = collections.Counter(); tool_n = collections.Counter()
    model_time = 0.0; idle = 0.0
    skill_reads = collections.Counter()
    last_user_ts = None
    tokens_in = tokens_cache = tokens_out = 0
    for r in rows:
        t = ts(r["timestamp"]); msg = r.get("message", {}); content = msg.get("content")
        if r["type"] == "assistant":
            if last_user_ts is not None:
                gap = (t - last_user_ts).total_seconds()
                if gap > 600:
                    idle += gap  # human away / session parked
                else:
                    model_time += gap
                last_user_ts = None
            u = msg.get("usage") or {}
            tokens_in += u.get("input_tokens", 0); tokens_cache += u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0); tokens_out += u.get("output_tokens", 0)
            for c in content or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    name = c.get("name", "?"); inp = c.get("input") or {}
                    if name == "Bash":
                        k = "bash:" + klass(inp.get("command", ""))
                    elif name in ("Read",):
                        p = inp.get("file_path", "")
                        k = "read:skill" if "/skills/" in p or "SKILL.md" in p or "/reference" in p else "read:file"
                        if k == "read:skill":
                            skill_reads[re.sub(r".*/(skills|reference)/", "", p)] += 1
                    elif name in ("Agent", "Task"):
                        k = "subagent"
                    elif name == "Skill":
                        k = "skill-load"
                    elif name.startswith("mcp__"):
                        k = "mcp:" + name.split("__")[1]
                    else:
                        k = name
                    pending[c.get("id")] = (t, k)
        else:
            if isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                        st, k = pending.pop(c["tool_use_id"])
                        d = (t - st).total_seconds()
                        tool_time[k] += d; tool_n[k] += 1
            last_user_ts = t
    wall = (t1 - t0).total_seconds()
    print(f"session {os.path.basename(path)}  window {t0:%Y-%m-%d %H:%M}..{t1:%H:%M}  wall {wall/60:.1f} min  (idle>10min gaps {idle/60:.1f} min)")
    print(f"  model (think+generate) {model_time/60:.1f} min   tools {sum(tool_time.values())/60:.1f} min   tokens in={tokens_in} cache={tokens_cache} out={tokens_out}")
    for k, v in tool_time.most_common(14):
        print(f"    {k:28s} {v/60:6.1f} min  n={tool_n[k]}")
    if skill_reads:
        print("  skill/reference reads:", ", ".join(f"{k}x{v}" for k, v in skill_reads.most_common(10)))

main()
