# Skills

![Version](https://img.shields.io/badge/version-2.9.2-blue)
![License](https://img.shields.io/badge/license-Apache--2.0%20%2B%20MIT-green)
![CI](https://github.com/mneves75/skills/actions/workflows/ci.yml/badge.svg)
![Claude Code](https://img.shields.io/badge/Claude%20Code-compatible-purple)

Skills for AI coding agents. Each installs into any tool that reads `SKILL.md` folders.

**New here?** Read [HOWTO.md](HOWTO.md) ([web version](https://mneves75.github.io/skills/howto.html)); site: [mneves75.github.io/skills](https://mneves75.github.io/skills/): what each skill does, how to trigger it, and an example for every one (those recorded from real runs and those written as illustrations are each labelled as such).

## Available Skills

Describe the task instead of memorizing skill names. The [situation-routing guide](docs/skill-routing.md)
provides a small agent instruction, phase-change examples and checks for missed selections.
Installing skills alone does not install that instruction into your other projects.

For compact task prompts, bounded retries and model routing, see
[Using skills with less repeated work](docs/usage-efficiency.md). Service level objectives and
incident reviews are not installable skills: read the [SRE guides](docs/sre-guides/README.md)
or paste one of the [SRE prompts](docs/sre-prompts.md), and check each draft against your
artifacts.

| Skill | Description |
|-------|-------------|
| [autoreview](skills/autoreview/) | Structured, isolated code review of a fixed Git target; ships its helper, security tests, and its own engine defaults |
| [chaos-engineering](skills/chaos-engineering/) | Write and run local adversarial tests against a diff or scoped code area (boundaries, nulls, money, hostile deps, concurrency), classify KILLED/SURVIVED/INCONCLUSIVE findings with a defense-lawyer check, and curate permanent regressions without editing production code |
| [untangle-codebase](skills/untangle-codebase/) | Diagnose structural coupling and plan a bounded refactor; implement when explicitly authorized, preserving contracts and safety mechanisms with observed baselines and independent acceptance |
| [council](skills/council/) | Bounded independent deliberation over a plan, or a scored review of a change: each available member CLI (Claude, Codex, pi, agy) answers without seeing the others; plan mode runs exactly the requested rounds, review mode stops when every member answers SHIP IT or the cap ends; advisory, never verification |
| [full-stop](skills/full-stop/) | Take a change unattended to a proven, reviewed PR that is ready for you to merge: proof, a bounded review by a model that did not build it, a problem-first PR, CI and review bots watched to the merge gate; never merges |
| [takeover](skills/takeover/) | Finish someone else's PR, branch or agent thread toward its original goal while keeping the original contributors' credit |
| [modernize](skills/modernize/) | Rebase an aging PR and decide whether it should still exist: MODERNIZE, REWORK or CLOSE, with evidence from the base branch |
| [babysit-pr](skills/babysit-pr/) | Watch a PR through CI and review bots and fix the real findings; ships `pr-wait`, an event watcher that treats GitHub billing blocks as infrastructure, with a fake-`gh` test |
| [leaving-pr-comments](skills/leaving-pr-comments/) | Format and attribute the GitHub comments an agent posts for you |
| [imagegen-frontend-mobile](skills/imagegen-frontend-mobile/) | Generate coherent iOS or Android screen and flow images, with platform conventions, visual QA, and no code |
| [mneves-chatgpt-search](skills/mneves-chatgpt-search/) | Improve ChatGPT Search discovery, citations and referral attribution using official guidance, separate search/training policies and verifiable evidence |
| [mneves-agent-readiness](skills/mneves-agent-readiness/) | Evaluate codebase readiness for AI agents: 9 pillars, maturity levels L1–L5, local-only |
| [mneves-expert-review](skills/mneves-expert-review/) | Scoped stress test: objective, first principles, relevant research, one combined challenge, distinct alternatives, improved deliverable |
| [mneves-handoff](skills/mneves-handoff/) | Clipboard-ready, path-free prompt that hands a task to another agent for independent review and discussion first |
| [mneves-mode](skills/mneves-mode/) | Explicit operator mode (`/mneves-mode` or "use mneves mode") that frames a task, orders its phases from change to release, and runs each gate through the installed skill or a stated fallback |
| [mneves-render](skills/mneves-render/) | Build project-local Markdown renderers for HTML, editable DOCX and PDF, with shared design, tested starter templates and content/visual verification |
| [mneves-motion-film](skills/mneves-motion-film/) | Make a short product film from a brief: text quoted from the product's pages, synthesized music on a beat grid, Remotion render, and scripted checks for facts, contrast, loudness, codecs and audio sync, reviewed by a fresh reviewer for up to five rounds, then delivered with any open problem listed |
| [mneves-security](skills/mneves-security/) | Evidence-backed security/privacy audit and vulnerability hunting (candidates must name a crossed boundary and survive a fresh disprover), ordered remediation, authorized safe fixes and the mandatory gate before every staging or production deploy, using current OWASP guidance, adversarial review and independent acceptance |
| [security-audit](skills/security-audit/) | Six-phase, coverage-led source audit with independent candidate and final verification, three finding verdicts, a schema-checked ledger and machine-readable findings; ships its Node validators and tests, and is not a deploy gate |
| [mneves-production-readiness](skills/mneves-production-readiness/) | Gate staging and production deploys on production readiness: a ledger of evidence-backed controls (data, recovery, money, operations, ownership), a verdict per target and a detailed fix plan; security rows delegate to `mneves-security` |
| [mneves-fable-orchestrator](skills/mneves-fable-orchestrator/) | One coordinator assigns independent tasks, keeps reviewers separate from builders and verifies results. Includes [T3 Code dispatch](skills/mneves-fable-orchestrator/references/t3-dispatch.md) and [usage measurement](docs/usage-efficiency.md#check-local-t3-coverage). Ships [`codex-lane`](skills/mneves-fable-orchestrator/tools/codex-lane) |
| [mneves-ship-deploy](skills/mneves-ship-deploy/) | Deploy the pushed commit, prove it live, then tag, through dev (when present) and staging without redundant confirmation; explicit approval of the exact candidate before production; ships a release-contract check |
| [mneves-teach-back-srs](skills/mneves-teach-back-srs/) | Spaced-repetition learning through codebase teach-back sessions (SM-2 + SQLite) |
| [mneves-verify](skills/mneves-verify/) | Independent verification before done/fixed/shipped: fresh context checks the artifact against criteria, PASS/FAIL/BLOCKED |
| [mneves-youtube-decision-system](skills/mneves-youtube-decision-system/) | Decision-engineering workflow for YouTube long-form and Shorts: revealed-preference research, packaging, 4 Ps hook, acceptance-criteria scripting, and post-publish diagnosis |
| [mneves-openbot-routine-pre-wake-checks](skills/mneves-openbot-routine-pre-wake-checks/) | Add fail-open compiled Go pre-wake checkScripts and Executor code-mode batching to scheduled OpenBot routines so idle cycles skip at zero tokens |
| [mneves-bot-mncode-bridge](skills/mneves-bot-mncode-bridge/) | Bridge mncode threads and OpenBot agent chats: notices carry the originating thread id, and user-approved OpenBot replies return to the same mncode thread |
| [mneves-explainer-documentary](skills/mneves-explainer-documentary/) | Plan and script Vox-style journalistic explainer documentaries from a verifiable question with 2.5D archive collages, maps, diagrams, and audio pacing |
| [mneves-shorts-2d-in-3d](skills/mneves-shorts-2d-in-3d/) | Direct 50-62s vertical 9:16 micro-stories with expressive 2D characters in textured 3D worlds, word-by-word captions, and cross-section reveals |
| [mneves-shorts-mechanism-inside](skills/mneves-shorts-mechanism-inside/) | Direct 28-32s retro-3D arcade-style vertical engineering Shorts with stepped slow-motion, numbered cards, X-ray views, speed ramp, and seamless loop |

Code-review workflows use local [cccc](https://github.com/moznion/cccc) when available
to measure supported source complexity, alongside independent adversarial review and tests.
It is optional, runs locally and never makes low scores an approval. The portable
[installation and evidence procedure](skills/autoreview/references/complexity.md) ships
with `autoreview`, including a pinned checksum-verified installer and real CLI controls.

## Collections

Third-party skill packs vendored with their upstream names and licenses. They sit outside
`skills/`, so the default install below leaves them out.

| Collection | Skills | Install |
|---|---|---|
| [pstack](collections/pstack/) | 43 engineering workflow skills from Lauren Tan's pstack, via the pstack-claude port and pinned to the official upstream: `poteto-mode`, `architect`, `interrogate`, `swarm`, `reframe`, `how`, `why` and more | `npx skills@latest add https://github.com/mneves75/skills/tree/main/collections/pstack/skills` |

Its README lists the deviations from upstream and the name collisions with Matt Pocock's
skills (`tdd`, `teach`).

## Install

The fastest path is the [skills CLI](https://github.com/vercel-labs/skills) (`npx skills`),
which discovers every `skills/*/SKILL.md` in this repo and links it into the agents you pick
(Claude Code, Codex, OpenCode, Cursor, Cline, Windsurf, Gemini CLI, pi and 70+ more):

```bash
# Interactive: choose skills and agents
npx skills@latest add mneves75/skills

# Everything, all detected agents, no prompts (user-wide install)
npx skills@latest add mneves75/skills --all -g -y

# One skill into one agent
npx skills@latest add mneves75/skills --skill mneves-verify -a claude-code -y

# See what's available / keep up to date / remove
npx skills@latest add mneves75/skills --list
npx skills@latest update
npx skills@latest remove mneves-verify
```

User-wide installs land where each agent looks: `~/.claude/skills/` for Claude Code and
`~/.agents/skills/` for Codex (which also reads `.agents/skills/` inside a repository).
Project-scoped installs (omit `-g`) land in `./.claude/skills/`, `./.agents/skills/`, etc.,
and can be committed with the project.

### Manual (git clone)

Any tool that reads `SKILL.md` folders works with a plain clone:

| Tool | Command |
|------|---------|
| Claude Code | `git clone https://github.com/mneves75/skills.git ~/.claude/skills/mneves-skills` |
| Codex | `git clone https://github.com/mneves75/skills.git ~/.agents/skills/mneves-skills` (Codex reads `~/.agents/skills` and `.agents/skills` in a repository) |
| [pi](https://github.com/badlogic/pi-mono/tree/main/packages/coding-agent) | `git clone https://github.com/mneves75/skills.git ~/.pi/agent/skills/mneves-skills` |
| [OpenCode](https://opencode.ai/) | `git clone https://github.com/mneves75/skills.git ~/.config/opencode/skills/mneves-skills` |
| Cursor | `git clone https://github.com/mneves75/skills.git ~/.cursor/skills/mneves-skills` |
| Shared catalog (any tool) | `git clone https://github.com/mneves75/skills.git ~/.agents/skills/mneves-skills` |

Update a clone with `git -C <dir> pull`.

### Check the install

If you link skills one by one instead (one symlink per skill into each agent's directory), a
skill added in a later release is not linked until you add it; the agent simply never lists it.
Rerun `npx skills@latest add mneves75/skills --all -g -y`, or check three separate things:

1. **Entrypoint present**: each skill's `SKILL.md` is in the agent's directory.
2. **Full package present**: its `references/`, `assets/` and scripts are there too. A copied
   `SKILL.md` alone loads, then fails when it opens a reference.
3. **Discovered at runtime**: start a fresh session and ask the agent which skills it can
   see. A skill on disk that the agent does not list sits in a directory that agent does not
   read, or the agent needs a restart.

```bash
# from the repo root; set DIR to the agent's skills directory. Checks 1 and 2 only.
DIR=~/.claude/skills
for s in skills/*/; do
  n=$(basename "$s")
  if [ ! -e "$DIR/$n/SKILL.md" ]; then echo "missing entrypoint: $n"; continue; fi
  git ls-files -- "$s" | while read -r f; do
    test -e "$DIR/$n/${f#skills/$n/}" || echo "incomplete: $f"
  done
done
```

## Readiness check (tool)

`mneves-agent-readiness` uses a Bun + TypeScript assessor with no runtime dependencies. It
comes with the repository (a full clone), not with a single-skill install.
It assesses the current directory:

```bash
git clone https://github.com/mneves75/skills.git
cd skills/tools && bun install
cd /path/to/your-project
/path/to/skills/tools/readiness-check.sh --format=html --output=report.html
```

Redirect stdout to save a Markdown, HTML or JSON report. Progress goes to stderr.
`--help` lists every option (`--min-level` for CI gates, `--app` for monorepos, `--skip-tests`).
The compiled checker starts without Bun, but JavaScript and TypeScript checks still use `bun` for builds and tests and `bunx` for lint.
The skip flags skip only the test-run and build-verification checks. Lint, type, dependency
and task-listing checks still run the project's toolchain (`mvn compile`, `./gradlew`,
`cargo check`, `cargo clippy`, `bunx eslint` and similar), which can execute code the
repository controls, so assess only repositories you trust, or run the tool in a sandbox.

## Example report

Report generated by the tool on 2026-08-26 with `--skip-tests --skip-build` (test-run and build-verification checks skipped; its lint checks still ran the project's tools). **[View Live Report →](https://mneves75.github.io/skills/)**

| Project | Language | Level | Score | Report |
|---------|----------|-------|-------|--------|
| FastAPI (`9a8a13f`, 2026-08-25) | Python | L3 | 61.7% | [View](https://mneves75.github.io/skills/fastapi.html) |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

Publishing follows [Preparing a Release](CONTRIBUTING.md#preparing-a-release): merging to
`main` publishes the site after CI succeeds. Security and readiness gates remain separate
from CI and merge approval; their current tracked assessment is in [the readiness ledger](docs/readiness/ledger.md).
The current Pages workflow requires the repository owner for manual publication, including rollbacks.

## License

Original work in this repository is Apache-2.0. The adapted skills (`autoreview`, `babysit-pr`,
`chaos-engineering`, `council`, `full-stop`, `imagegen-frontend-mobile`, `leaving-pr-comments`, `mneves-handoff`,
`modernize`, `security-audit`, `takeover` and `untangle-codebase`) and the [`pstack`](collections/pstack/) collection
retain their upstream MIT licenses and copyrights; see the `LICENSE` file in each directory and
[`NOTICE`](NOTICE).

The repository's readiness tooling runs locally. Image-generation workflows may send prompts and
references to the configured image provider; autoreview sends scanned review inputs to the
selected review provider; council sends the task, plan or diff you approve to each member CLI's
provider, and its members can read the repository you point them at; codex-lane sends each
delegated brief, and whatever Codex reads to answer it, to Codex under your account; the
motion-film reviewer step sends the brief and contact sheets to the reviewer CLI's provider, and
its capture step opens the URL you give in a local headless Chrome. Authorize private-content
disclosure before any of these workflows.

## Acknowledgments

The pillar/maturity-level structure follows the shape of [Factory.ai](https://factory.ai/agent-readiness)'s commercial Agent Readiness assessment. This tool is an independent, open-source, local-only implementation with its own checks and scoring.

## Related

- [Anthropic Skills](https://github.com/anthropics/skills) - Official specification
- [pi coding agent](https://github.com/badlogic/pi-mono/tree/main/packages/coding-agent) - Open-source coding agent with skills support
- [OpenCode](https://opencode.ai/) - Terminal-based AI coding assistant with skills support
- [OpenSkills](https://github.com/numman-ali/openskills) - Universal skills loader
- [skills CLI](https://github.com/vercel-labs/skills) / [skills.sh](https://skills.sh) - `npx skills` installer and registry
