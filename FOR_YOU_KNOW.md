# FOR_YOU_KNOW.md: mneves-skills, explained plainly

Re-read after months away. The enforceable rules live in [`AGENTS.md`](./AGENTS.md) (canonical);
the shipped record lives in [`CHANGELOG.md`](./CHANGELOG.md); current state and lessons live in
[`MEMORY.md`](./MEMORY.md) + `memory/YYYY-MM-DD.md`. This file is the "why", not the "what".

## The one idea

This repo ships **skills**: reusable instruction modules for AI coding agents. A skill is a
folder under `skills/` with a `SKILL.md` (YAML frontmatter: `name:` + `description:`, then the
procedure). A skill may add a `README.md` when longer human-facing documentation helps. The
frontmatter `description:` is the routing signal agents use to decide whether to load the skill,
so it names the trigger conditions.

Skills are tool-agnostic by design: the same folder installs into pi, Claude Code, OpenCode,
Cursor, Codex, etc. by symlinking it into that tool's skills directory.

## The decisions that look odd and aren't

**Security is a procedure, not a universal scanner.** `mneves-security` traces actual
trust boundaries and uses the target project's scanners and tests. Its source reference
refreshes official guidance at audit time, while its report separates local evidence,
live provider state and independent acceptance. An audit never silently grants delivery
authority or promises that the application is completely secure.

**A deep audit is a different product from a deploy gate.** `security-audit` is Cloudflare's
coverage-led source audit: a ledger of source units, independent validation of every candidate,
three verdicts, and machine-readable records that two validators check. Its value is the ledger,
because it turns "nothing found" into a claim about units actually read. It still is not a gate:
it does not probe a deployment, does not decide whether you may ship, and does not fix anything.
Those stay with `mneves-security`, which imports an audit's records only as untrusted candidates.
Shipping both, instead of growing one skill, keeps each `description` narrow enough to route.

**The council argues; it never proves.** `council` keeps Kitze's protocol — independent members,
own history only, exactly the rounds requested, faithful objection record — and drops the parts
that could not be made safe: members that would run without a read-only boundary, and a Gemini
headless path that exits Plan Mode into unattended execution. Agreement is advice, so a plan that
the council approved still needs tests and a verifier.

**A fallback seat must be named.** The orchestrator's Defaults block carries one local fallback
lane for hosts with no Claude or Codex seat. It exists so work can continue when a provider is
missing or out of quota, not so a substitution can pass unnoticed: it is announced, reported, and
refused wherever a model is named or the reviewer must differ from the builder. One local model
reviewing its own output is self-review, not independent review.

**Production readiness is a separate skill from security.** The launch checklist covers
data loss, wrong money, silent outages and one-person dependencies as much as attackers.
`mneves-production-readiness` owns those controls and imports security and compliance rows from
`mneves-security`, so each skill's description routes the right questions. Its gate stays
cheap by reassessing only what a diff touches, and its record lets a release script refuse a
deploy the gate never saw. The record proves the gate ran; it never authorizes production.

**Objectives and incident reviews are guides, not skills.** They were tried as two skills,
`mneves-slo` and `mneves-incident-learning`, under a rule written in advance: a skill stays
only if it behaves better than a competent prompt with no new wrong behaviour, or the same and
is observed loading on its own. After four rounds both loaded on their own and stayed out of
unrelated requests, and some answers improved, but each also made a new claim no input showed
(a data gap "closed" by a count, a loss ceiling read from a backup schedule). Better on average
does not excuse a new way to be wrong, so both entrypoints were retired. The procedures live on
in `docs/sre-guides/` and `docs/sre-prompts.md`, read when someone asks for them, and their
answers still need checking against the evidence. A draft objective still blocks nothing.

**Original skills carry the `mneves-` prefix.** A rename in 1.3.0 collapsed three near-collisions
with upstream/community skill names. An adapted third-party skill instead keeps its upstream name,
license, copyright, and provenance so its origin stays obvious, unless that name collides with
another widely installed skill or the owner chooses to prefix it (`mneves-handoff`); then
it takes the `mneves-` prefix and the provenance records the upstream name. Directory name and
frontmatter `name:` always match.

**Skills that lost to a zero-skill baseline were retired.** In 2.0.0, a blinded single-scenario A/B
evaluation (pinned at `fcfc1a8` before the removals) compared six skills without deterministic
tooling against the same base model with no skill loaded. `mneves-superaudit`,
`mneves-socratic-tutor`, and `mneves-eli5` scored below the zero-skill baseline (`-2`, `-2`, `-1`),
so all three were retired with owner approval rather than kept in the routing budget, while
`leaving-pr-comments`, `mneves-expert-review`, and the SQLite-backed `mneves-teach-back-srs`
stayed. The catalog hygiene guard (`tools/scripts/check-catalog-hygiene.py`) and confusion-matrix
eval (`tools/scripts/catalog-eval.py`) keep descriptions bounded and detect routing conflicts across
the catalog.

**One skill per objective.** 3.0.0 went through all 30 root skills with one question: if someone asks
for this, is there exactly one skill that should answer? Three YouTube format skills and the YouTube
workflow answered the same request at different depths, so the formats became references inside the
workflow. `council` could also review a diff, which is what `autoreview` is for, so it now argues only
about plans. Skills that look alike but end in different things stayed apart: `security-audit` produces
a coverage ledger, `mneves-security` fixes and decides whether a deploy may go ahead.

**`imagegen-frontend-mobile` is archived.** It gave general advice about mobile concept images and
shipped no script or check, so nothing in it could be verified. It stays in `archive/` with its license
because it is an attributed adaptation. The installed upstream procedure was
1,465 lines and repeated aesthetic rules many times. The version here keeps the useful sequence
(define screens, lock a system, generate, inspect, correct) while making platform familiarity,
truthfulness, private-reference handling, and the limits of static accessibility evidence explicit.
Its MIT license travels inside the skill directory; the rest of the repository remains Apache-2.0.

**Some skills need executables.** `mneves-fable-orchestrator/tools/codex-lane` is a bash
wrapper installed by symlink onto `PATH`; `mneves-teach-back-srs/scripts/srs_db.py` is a Python
helper run from its skill directory. The repo copies are canonical. They are distinct from the
repository's own `.githooks/pre-commit` guard. `autoreview` packages a Python review CLI and its
tests because subprocess isolation, credential scanning, and source integrity need enforcement
in code. It is an MIT-licensed adaptation with a pinned upstream revision and local maintenance,
so an installation does not depend on another checkout. `mneves-render` supplies tested Pandoc
starters and a small Python AST policy guard; its actual renderer belongs in the receiving
project. `mneves-ship-deploy` ships release-contract checks and reference shell scripts. `security-audit`
ships Cloudflare's two dependency-free Node validators and their complete test suites, because a
coverage claim and a findings record need deterministic checks; a green validator run still does
not prove a finding or the absence of one. The remaining skills are Markdown-only; `council` is
one of them deliberately, since its protocol is instructions, not a program. The readiness
assessor lives in the root `tools/` project.

**pstack lives in `collections/`, not `skills/`.** Its skills ship TypeScript helpers,
reference chains and model names that the `skills/` rules forbid. A copy generated by a sync
script keeps upstream updates cheap; a rewrite would not. Being outside `skills/` also keeps it
out of the default install, so someone who wants only the `mneves-*` skills does not also get the collection.

**`mneves-verify` ships no scripts at all.** It is deliberately machinery-free: the whole skill
is a procedure (independent context, evidence routes, one correction + one reverify, then
PASS/FAIL/BLOCKED). The rule "no scripts/dependencies/scaffolding" is part of its contract, not
an accident of laziness.

**Complexity is evidence, not an approval.** Review skills use optional local `cccc`
to find functions worth examining, while tests and independent adversarial judgment still
decide correctness. The installer and reviewed release hashes live inside autoreview for
single-skill portability. It refuses replacement and changes no shell configuration.
Empty scans, skipped files and parser recovery are checked explicitly because a successful
process exit alone does not prove complete analysis. Existing repository policy takes
precedence over arbitrary global score limits.

**`mneves-chatgpt-search` separates access from outcomes.** OpenAI's search crawler is
independent of its training crawler. A site can allow search while retaining its training
restrictions. Readable HTML and truthful attribution make a site useful; neither a discovery
file nor a successful synthetic request proves that ChatGPT cites it. The skill therefore
reports actual crawling, citations and reader referrals separately, and reuses existing
site infrastructure instead of adding a special content or analytics system.

## The repo's own guard: ast-grep

The repository itself is guarded by two ast-grep rules: reject `as any` in TypeScript
(`rules/no-as-any.yml`) and TSX (`rules/no-as-any-tsx.yml`), both wired through `sgconfig.yml`.
A blocking pre-commit hook
(`.githooks/pre-commit`, active via `git config core.hooksPath .githooks`) **fails closed** if
ast-grep is missing. This is the repo practicing what `mneves-verify` preaches: a checkable
outcome enforced by a real tool, not a prose promise. The `tools/` TypeScript must keep passing
it; the natural replacement for `as any` is `unknown` + a narrowing guard.

## Before you touch things

- `VERSION` is the single source of the version; the README badge and `CHANGELOG.md` top entry
  must match it. (1.4.0 shipped with the badge still reading 1.2.0; that was the bug.)
- Adding a skill touches five places: its `SKILL.md` (plus `README.md` when useful), the root `README.md`
  table + badge, `AGENTS.md` (tree; `CLAUDE.md` just imports it), `VERSION`, and
  `CHANGELOG.md`.
- `tools/` is a separate Bun project (`tools/package.json`, lockfile committed). Its runtime is
  Bun; there are no external runtime deps, only dev deps (Biome, TypeScript, bun-types,
  ast-grep and marked). CI installs that locked tree; the site build uses its marked binary.
- Shipped text must work from a stranger's clone: no home paths, no machine layout. CI checks
  the skill layout the `npx skills` CLI relies on (folder name == frontmatter `name`).

## Where things live

| Need | Go to |
|------|-------|
| Enforceable rules | `AGENTS.md` (canonical; `CLAUDE.md` imports it) |
| What shipped, when | `CHANGELOG.md` |
| Current state, lessons | `MEMORY.md` + `memory/YYYY-MM-DD.md` |
| A skill's procedure | `skills/<name>/SKILL.md` |
| A skill's docs | `skills/<name>/README.md`; usage with examples in `HOWTO.md` |
| The public site | `site/` (landing `index.html` hand-written except the changelog rows; `howto.html` generated; both by `tools/scripts/build-site.sh`; sample report) |
| The repo's own lint guard | `sgconfig.yml` + `rules/no-as-any.yml` + `rules/no-as-any-tsx.yml` + `.githooks/pre-commit` |
| Assessment tool | `tools/readiness-check.sh` |
