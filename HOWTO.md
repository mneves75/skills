# How to use these skills

This page shows what each skill does, how to trigger it, and what a session looks like. For the one-line summaries see the [README](README.md); for the exact
procedure an agent follows, open `skills/<name>/SKILL.md`. Service level objectives and
incident reviews are not skills: use the [SRE guides](docs/sre-guides/README.md) and
[prompts](docs/sre-prompts.md) on request.

## Install once

```bash
npx skills@latest add mneves75/skills --all -g -y
```

That links every skill into the agents found on your machine (Claude Code, Codex, Cursor,
OpenCode, pi and others). Check what got installed with `npx skills@latest list`. If you
prefer git, clone the repo into your agent's skills directory; the README has the paths. If a
skill never shows up in your agent, it was probably not linked; the README's "Check the install"
lists what each agent directory is missing.

The readiness tool runs locally and runs the assessed project's own build, lint and test tools,
so point it only at repositories you trust. An image-generation skill may send prompts and authorized
references to the image provider configured in your agent. Autoreview sends authorized review
inputs to the selected review provider after scanning them for credentials. Council sends the
task, plan or diff you approve to each member CLI's provider, and its members can read the
repository you point them at; codex-lane sends each delegated brief, and what Codex reads to
answer it, to Codex under your account; the motion-film reviewer step sends the brief and contact
sheets to the reviewer CLI's provider.

A skill is loaded when the agent decides your request matches its `description`. You can
also name it directly: in Claude Code, `/mneves-verify` or "use the autoreview skill".

### Choose by situation

Describe your goal; the agent should choose the most specific available skill and say why once.
Keep that selection for small follow-ups, then reassess when the goal or phase changes—for
example, implementation to independent verification. Required release gates still apply.
The [routing guide](docs/skill-routing.md) links to a copyable instruction for your project's
`AGENTS.md` or `CLAUDE.md`, troubleshooting and an evaluation procedure. Installing this
collection does not automatically change those instructions in other projects.

| Skill | Use it when you want to… | Say something like |
|---|---|---|
| [`autoreview`](#autoreview) | review a fixed Git target with an isolated AI reviewer | "use autoreview on my local changes, including P3 findings" |
| [`chaos-engineering`](#chaos-engineering) | write and run local adversarial regression tests against a diff without editing production code | "chaos-test the payment rounding diff on this branch" |
| [`untangle-codebase`](#untangle-codebase) | diagnose structural coupling or implement an explicitly scoped refactor | "refactor duplicated tax logic in src/checkout/, preserving public entrypoints" |
| [`council`](#council) | get independent members to argue with a plan before you commit to it | "convene the council on this migration plan, two rounds" |
| [`full-stop`](#full-stop) | take a change unattended to a proven, reviewed PR ready for you to merge, never merged (explicit request only) | "/full-stop" or "run full-stop" |
| [`takeover`](#takeover) | finish someone else's PR, branch or agent thread while keeping their credit | "take over this PR" |
| [`modernize`](#modernize) | rebase an aging PR onto its current base and decide whether it should still exist | "modernize this PR" |
| [`babysit-pr`](#babysit-pr) | monitor a pull request through review and CI | "babysit this PR" |
| [`leaving-pr-comments`](#leaving-pr-comments) | format and attribute GitHub comments an agent posts for you | "leave a review comment on this PR" |
| [`mneves-handoff`](#mneves-handoff) | hand a task to another agent, review first | "handoff the flaky login test" |
| [`mneves-mode`](#mneves-mode) | run one task from change to release with every gate in order | "/mneves-mode add rate limiting to /api/login" |
| [`mneves-render`](#mneves-render) | build repeatable HTML, Word and PDF exports from Markdown | "write a renderer for my Markdown reports" |
| [`mneves-motion-film`](#mneves-motion-film) | make or update a short product film from a brief | "make a launch video for this product" |
| [`mneves-security`](#mneves-security) | hunt vulnerabilities, audit security/privacy, plan remediation, apply authorized safe fixes and gate every staging or production deploy | "audit security and privacy; fix confirmed local issues; do not deploy" |
| [`security-audit`](#security-audit) | run a deep, coverage-led source audit with a ledger and machine-readable findings | "full security audit of this codebase, with the coverage ledger" |
| [`mneves-production-readiness`](#mneves-production-readiness) | check an app is ready for paying customers before each staging or production deploy | "is this ready for production? give me the fix plan" |
| [`imagegen-frontend-mobile`](#imagegen-frontend-mobile) | generate mobile screen or flow images, not code | "design a 4-screen iOS onboarding flow" |
| [`mneves-chatgpt-search`](#mneves-chatgpt-search) | improve ChatGPT Search discovery and measure citations/referrals | "improve this site's ChatGPT Search visibility" |
| [`mneves-expert-review`](#mneves-expert-review) | stress-test a plan or answer before it ships | "challenge this design" |
| [`mneves-verify`](#mneves-verify) | get an independent PASS/FAIL before "done" | "verify it", "prove it" |
| [`mneves-fable-orchestrator`](#mneves-fable-orchestrator) | route independent work by capability | "delegate the backend to codex" |
| [`mneves-agent-readiness`](#mneves-agent-readiness) | measure how agent-friendly a repo is | "why does the agent struggle here?" |
| [`mneves-teach-back-srs`](#mneves-teach-back-srs) | learn a codebase with spaced repetition | "let me explain the auth flow" |
| [`mneves-ship-deploy`](#mneves-ship-deploy) | prepare verified staging, then approve the exact candidate before production | "ship-staging" or "ship-prod" |
| [`mneves-youtube-decision-system`](#mneves-youtube-decision-system) | research, package, hook, script, and diagnose YouTube long-form or Shorts | "plan and script a YouTube video using revealed-preference research and the 4 Ps hook" |
| [`mneves-openbot-routine-pre-wake-checks`](#mneves-openbot-routine-pre-wake-checks) | gate scheduled OpenBot routines with fail-open compiled Go pre-wake checks and code-mode batching | "add compiled Go pre-wake checkScripts to my active OpenBot routines" |
| [`mneves-explainer-documentary`](#mneves-explainer-documentary) | script a Vox-style journalistic explainer documentary from primary sources | "script a 90-second explainer documentary on why two meshed gears turn at different rates" |
| [`mneves-shorts-2d-in-3d`](#mneves-shorts-2d-in-3d) | direct a 50-62s vertical 2D-in-3D micro-story Short with a cross-section reveal | "direct a 55-second 2D-in-3D Short explaining why a pinhole projects an image upside down" |
| [`mneves-shorts-mechanism-inside`](#mneves-shorts-mechanism-inside) | direct a 28-32s retro-3D engineering Short with stepped slow-motion and seamless loop | "direct a 32-second retro-3D engineering Short showing how an LLM predicts the next token" |

---

## untangle-codebase

**What it does.** Examines whether pieces should change together: hidden links, needless
links and surplus. Uses concrete callers and behavior, a dependency graph and available
Git history to connect prioritized problems to minimal fixes in a decision log. Freezes
scope, contracts and completion criteria, establishes an observed baseline, verifies each
coherent unit and runs final regression, adversarial review and independent acceptance.

**When to use it.** A specific code area has duplicated rules, implicit dependencies or
coupling that makes changes spread. Naming the skill alone yields diagnosis and a plan,
then waits for edit approval. An explicit refactoring request already authorizes its
in-scope implementation; review-only requests remain read-only. A missing, ambiguous or
invalid target never silently becomes the whole repository.

**Prerequisites.** Repository read access and its existing verification tools; Git history
helps when available. Markdown only: no helper executable, model pin, new dependency or
sibling skill is required by the procedure. Independent review and acceptance use the host's permitted
mechanism; when unavailable, the agent discloses that, performs a focused self-check and
marks those required gates BLOCKED.

**Example** (illustrative; not an observed run).

```text
Use untangle-codebase to refactor duplicated price/tax logic in src/checkout/.
Preserve both public entrypoints, integer per-line rounding and the empty-order result.
No comment or test cleanup.
```

1. It reads the target, callers and tests, runs the existing entrypoint checks and records
   rounding boundaries and empty-order behavior before edits.
2. It compares extracting the shared rule with retaining duplication or adding a pricing
   framework, chooses the smallest justified design and records the evidence and costs.
3. It updates in-scope callers together and verifies the same contracts, malformed inputs
   and affected flows. A bounded transient retry or authorization wrapper stays unless
   equivalent behavior is demonstrated; incidental bug fixes require their own scope.
4. Fresh adversarial review challenges its assumptions; independent acceptance checks the
   frozen criteria. The report lists actual PASS/FAIL/BLOCKED outcomes and evidence limits.

**Cleanup boundary.** Comment cleanup and test cleanup need separate explicit opt-ins.
Invariants, external constraints and legitimate wiring assertions stay protected. Before
test deletion or rewriting, every assertion needs a preservation map and executed equivalent
replacement proof that catches a controlled regression. Missing proof means keep; a failing
test is investigated rather than weakened. No broad automatic cleanup trigger is added.

Loading a supplied `SKILL.md` demonstrates procedure use, not native host discovery.
Likewise, local flow checks are not deployed proof. Install discovery and behavioral trials
must be checked separately when evaluating adoption.

Procedure: [SKILL.md](skills/untangle-codebase/SKILL.md).
Source and adaptations: [UPSTREAM.md](skills/untangle-codebase/UPSTREAM.md).

---

## mneves-security

**What it does.** Inspects the actual source and trust boundaries, checks current official
OWASP guidance, records evidence-backed findings and produces an ordered remediation
plan. In fix mode it applies minimal confirmed patches, tests legitimate and denied
behavior, and runs adversarial review and independent acceptance. It covers privacy,
database/resource isolation, auth failures, headers/cookies, validation, secrets, API
keys, rate/cost protection, bot controls/CORS, logging/errors and dependencies, with
AI/agentic/mobile checks when those surfaces exist. A full audit also hunts the attack
classes the inventory makes reachable (HTTP framing, client side, CI and release, cloud,
messaging, resource spend, data lifecycle, local IPC, native code, agents) and ends with a coverage critic. A
candidate becomes a finding only when it names the principal, input, control, boundary,
affected resource and observed result with positive evidence, and a fresh verifier failed
to disprove it.

**When to use it.** You want an engineering security/privacy audit of an MVP, SaaS, API
or AI application, or safe implementation of its confirmed remediation items. Audit
and plan requests remain read-only; a fix request authorizes its in-scope local patches.

**Deploy gate.** Every dev-stop, staging or production deploy runs it first, whatever starts
the deploy (`ship-staging`, `ship-prod`, a release script, CI, TestFlight, an over-the-air
update or a store upload). It
audits the exact candidate in full: the twelve areas plus 32 launch controls (`SEC-01` to
`SEC-23`, `CMP-01` to `CMP-09`). It returns a fix plan and a PASS, BLOCK or WAIVED verdict
for that commit and target. A confirmed Critical or High finding blocks every target until
it is fixed, disproved or waived by you by name; for production, every unmet applicable
launch control and a missing independent acceptance also need your named waiver. One audit
serves every target of the same tree, a rollback to a gated build needs none, and an urgent
fix ships under your waiver with its audit right after. Without the skill, a release is
blocked until it is installed or you waive the gate. The report stays private; public PRs
and changelogs cite only the verdict and finding IDs.

**Illustrative request (Codex):**

```text
Use $mneves-security on this repository. Review the entire first-party source,
create a detailed remediation plan and fix confirmed local code/config gaps.
Preserve existing product behavior where safe. Run the documented gates and
independent verification. Do not merge, change provider settings or deploy.
```

For a read-only assessment, say “audit only; do not change project files.” Claude Code
users can invoke `/mneves-security`; other agents can name it directly.

**Evidence.** Expect the eight-section engineering report, confirmed findings with a
severity, needs-validation records with the missing fact and the safe check that settles
it (no severity, and they never block a deploy by themselves), a source coverage ledger, exact checks/results, manual actions and launch
blockers. Local migrations and header files do not prove deployed policies or headers.
A public provider key is evaluated under its actual contract, not automatically labeled
a secret. NOT APPLICABLE needs evidence; blocked/untested controls never become PASS.

**Prerequisites and limits.** Ships no scanner or required integration. Uses the target
project's tools and current official documentation; missing retrieval is disclosed.
`mneves-fable-orchestrator`, `mneves-expert-review`, `code-review` and `mneves-verify` are
separately installed optional procedures
with inline fallbacks. Independent security acceptance still requires a fresh,
different-model verifier; when unavailable, the useful report remains available and
that assurance gate is BLOCKED. The skill provides engineering readiness, not legal
advice or a promise of complete security. Release actions retain explicit task/host authority.

Procedure: [SKILL.md](skills/mneves-security/SKILL.md).

---

## security-audit

**What it does.** Runs a deep, read-only source audit in six phases: reconnaissance, hunting in
waves assigned from a coverage ledger, candidate validation by a fresh verifier, structured
output, independent verification of the final records, and a target-neutral report. The ledger
is the point: it is a deterministic list of source units the run must cover, updated after every
agent returns, so "nothing found here" is a claim scoped to the units actually read. Findings
land in `findings.json` with exactly three verdicts — `confirmed`, `needs_validation`,
`rejected` — and the shipped Node validators check the records against `report-schema.json` and
the coverage claim against the ledger.

It audits source and bounded local execution. It does not probe deployments, gate a release, or
change the target: remediation, privacy/OWASP readiness and deploy verdicts stay with
`mneves-security`.

**Triggers.** "full security audit of this codebase", "deep source review", "pen-test review of
the source", or a request that names the coverage ledger or the findings JSON. A focused
question about one finding, an audit of a running deployment, or authorized fixes do not need
the full workflow — loading the skill is guidance until you ask for the complete run.

**Prerequisites.** A coding agent that can run parallel subagents, Node.js for the validators,
and an OS-enforced sandbox for any target-controlled build, test, browser or fuzzer. Source
inspection stays read-only; artifacts go to a fresh directory outside the target by default, and
writing inside the target needs your approval plus a directory version control ignores.

**Example** (illustrative). You point it at a service and set a spend ceiling:

```
full security audit of this repo, standard profile, budget 40 agents
```

1. It reads prior runs, writes `run-metadata.json`, and seeds `coverage-ledger.json` with stable
   unit IDs for the in-scope surfaces.
2. Hunters take disjoint ledger units and return structured candidates, not prose.
3. Each candidate goes to a fresh source verifier; duplicates consolidate by fingerprint.
4. Survivors are written with their verdicts and checked:
   `node validate-findings.cjs findings.json` and
   `node validate-coverage-ledger.cjs coverage-ledger.json`.
5. Fresh agents re-check the final records and reconciliation corrects what they find.
6. It derives `REPORT.md`, `FINDINGS-DETAIL.md` and `NEEDS-VALIDATION.md` from those records, so
   prose and JSON cannot drift apart. If the budget runs out, the run ends as `incomplete` with
   the unvalidated fingerprints named — never as a clean pass.

**Tips.**
- Set the profile and budget first. Profiles are `quick`, `standard` (default) and `deep`; the
  budget is a maximum number of agent invocations across all phases, and a strict one stops
  hunting instead of being exceeded silently.
- Re-run against the previous ledger and findings rather than starting over: unchanged units are
  revalidated, and the delta is the report.
- `needs_validation` is a real outcome, not a soft finding. It carries no severity and does not
  block a release on its own.
- The validators check structure and coverage, not truth. A green validator run proves neither a
  finding nor the absence of one.

Procedure: [SKILL.md](skills/security-audit/SKILL.md).

---

## mneves-production-readiness

**What it does.** Checks that an app will not lose or corrupt data, charge wrongly, fail
without anyone noticing, become impossible to undo, or depend on one person. It inspects the
actual project against 104 controls (data model and migrations, backups and restore, money,
time and text handling, delivery, queues and integrations, email, cost, monitoring and on-call,
testing, billing, public API, AI operations, user experience, maintainability and ownership)
plus 32 security and compliance rows that it takes from `mneves-security`. It records each
result with its evidence in a ledger, gives a verdict per target, and writes a fix plan with
files, steps, owner, acceptance check and rollback for every gap.

**When to use it.** Before an app first serves paying customers, and before each later deploy.
`mneves-ship-deploy` runs it for you: an assessment during review, then a binding run on the
exact commit before the dev stop (when the project has one), the staging deploy and again
before production. Staging blocks only on irreversible migrations and on a staging that can
touch real data or customers; security blocks come from the imported `mneves-security`
verdict. A standalone request is read-only.

**Illustrative request (Claude Code):**

```text
Use the mneves-production-readiness skill on this repository. Run a baseline,
tell me what blocks a production launch, and give me the detailed fix plan.
Do not change project files.
```

**How it stays cheap.** A full baseline runs on the first launch and every 90 days. Each
deploy reassesses only the domains its diff touches, plus a small always-on set: secrets,
new dependencies, rollback path, certificate expiry and the age of restore evidence. A
CSS-only change does not re-check billing. Controls that do not apply (a static site has no
migrations) are marked NOT APPLICABLE with the evidence.

**Evidence.** A control passes only with evidence at its minimum scope: reading the source
never proves a tested restore, an on-call rotation or a live certificate. Organizational items
(SOC 2, on-call, ownership of accounts) need a dated owner statement. Before a production
record, a fresh verifier rechecks every blocker that newly passed. Only you waive a blocker,
with an expiry; a comment in the code cannot.

**Release contract.** The run writes `<unit>/.scratch/readiness/<commit>/<target>.json`, using
the candidate's full commit id. Production records include `independent_acceptance: "pass"`. A release script that
declares contract version 2 refuses to deploy without a valid record for that exact commit and
target (see `mneves-ship-deploy`).

**Prerequisites and limits.** Markdown only; no scanner or network service. `mneves-security`,
`mneves-ship-deploy` and `mneves-verify` are separately installed; without them it runs reduced
security fallbacks, binds the record itself, and uses a fresh subagent as verifier. "Ready" means
the applicable blockers have evidence or your dated waiver, not that the app is risk-free.

Procedure: [SKILL.md](skills/mneves-production-readiness/SKILL.md).

---

## mneves-render

**What it does.** Helps any agent build a repeatable renderer inside your project. Markdown
stays authoritative; it produces only the formats you ask for: responsive HTML, editable
DOCX and/or print-ready PDF. It reuses existing tooling first and supplies Pandoc starter
templates when needed. HTML and PDF share a design; Word maps that design to document styles.

**When to use it.** You want a reusable project command for reports, proposals, documentation
or other Markdown files, with content-preservation checks and inspection of the actual pages.
It does not rewrite or summarize your source or require a specific agent vendor.

**Example** (illustrative).

> Use mneves-render to build a renderer for docs/report.md. Produce HTML, editable DOCX
> and PDF with our existing typography. Keep all content and citations. Add a repeatable
> command, inspect HTML at desktop and mobile widths, and inspect every PDF and DOCX page.

**What you receive.** The requested files, a project-local renderer and regeneration command,
plus the checks actually run and any unverified format limitations. Pandoc and a PDF engine
are external tools, not bundled dependencies; existing equivalent tools are fine. The Pandoc
starters also require Python 3.11+ for their bundled content-policy guard. They preserve
metadata and literal punctuation; the guard is not a resource sandbox or SVG sanitizer.

**Maintaining the starter.** Run `python3 skills/mneves-render/tests/test_check_ast.py` and
`python3 skills/mneves-render/tests/test_starters.py`. CI produces LibreOffice previews;
successful conversion still needs page-by-page visual inspection. Microsoft Word pagination
and PDF/UA conformance are separate checks, not implied by these tests.

Procedure: [SKILL.md](skills/mneves-render/SKILL.md).
Starter commands: [Pandoc recipe](skills/mneves-render/references/pandoc.md).

## mneves-motion-film

**What it does.** Turns a brief (product, URL, audience, what they should do at the end) into a
short product film and the evidence that it is right. Every line on screen is quoted verbatim
from the product's own pages; the music is synthesized in code on a beat grid, so each cut and
key press sounds on its frame; the film renders in a Remotion project and a reviewer that did
not build it watches it, for up to five rounds; after the fifth, the film is delivered with any
open problem listed.

**When to use it.** You want a demo, launch or explainer video for a product with a website,
and you want to be able to rebuild it after the site changes. Blank brief fields (length,
format, music, voice) are decided by the agent and logged with their reasons.

**Example** (illustrative).

> Use mneves-motion-film for https://example.com. Audience: junior developers on X. Last
> second: install it. Everything else is your call.

**What you receive.** The MP4 (H.264 yuv420p, AAC 48 kHz, faststart), the music alone, a
thumbnail sheet, and the brief, facts, timing and ledger files: every decision, every number a
check printed and every reviewer verdict, plus the seconds worth watching and hearing yourself.
The scripts need Python 3.11+ and ffmpeg; rendering needs Node and Remotion 4; `capture.py`
needs Chrome.

**Maintaining it.** Run `python3 skills/mneves-motion-film/tests/test_pipeline.py`: each check
passes on a synthetic film and refuses its own planted violation (audio two frames late, a cut
off the beat, yuv444p, a misquoted or unshown line, a faint pair, a seventh colour).

Procedure: [SKILL.md](skills/mneves-motion-film/SKILL.md).
Review briefs: [review.md](skills/mneves-motion-film/references/review.md).

## autoreview

### Local complexity and adversarial review

For supported code changes, the review skills use optional local
[cccc](https://github.com/moznion/cccc) for cognitive and cyclomatic complexity and always
challenge the weakest plausible assumption. Metrics identify code to inspect; tests and
independent standards/spec review still decide whether the change is correct.

The autoreview skill includes a portable checksum-verified installer. Obtain approval for
the destination when required, ensure its directory exists, then run:

```sh
python3 /path/to/autoreview/scripts/install-cccc.py /approved/bin/cccc
python3 /path/to/autoreview/scripts/check-cccc.py /approved/bin/cccc
```

It refuses replacement and does not edit PATH. The pin is maintained only in
`scripts/cccc-release.json`. macOS/Linux ARM64 and x86-64 binaries are supported; other
platforms use upstream release instructions. Single-skill installs keep the complete folder.

From the reviewed repository, preserve its config and collect focused evidence with
`cccc --no-cache --min 0 --pretty src/`. Record the version, config/target, expected files,
stdout, stderr and exit status. Reconcile reported files and parsing errors: a successful
exit can still mean partial or empty analysis. Table-config output stays a table and must
be checked accordingly. Missing tooling and unsupported source are reported; the remaining
review continues. See [the full procedure](skills/autoreview/references/complexity.md).


**What it does.** Freezes the chosen Git target, scans the outgoing input, runs a reviewer in
an isolated environment, validates its report, and rejects results if sources changed mid-review.
The helper prints its default model and reasoning tier at startup; Codex review has no
automatic model fallback on account-access failures. Optional engines include Claude, Amp, Pi,
Kimi (`--allow-kimi-argv-prompt`), and Antigravity CLI (`--engine agy`,
default `gemini-4-neon-xhigh` over stdin `stream-json` in strict sandboxed mode).

**Example** (illustrative; replace the installed path).

```sh
python3 /path/to/autoreview/scripts/autoreview --mode local --max-priority P3
```

Run from the repository being reviewed. Python 3.11+, Git, TruffleHog, and an authenticated
supported engine are required. No upstream checkout is required. For committed changes, use
`--mode commit --commit <sha>` or `--mode branch --base <ref>`.

The default threshold is P0 only; the example requests P3. Check the startup model and effort
because environment variables can override defaults. Authorize private-content disclosure
before sending inputs. Findings need verification against the actual code; a clean AI report
does not prove the absence of vulnerabilities. See [the skill README](skills/autoreview/README.md)
for testing and beta installation.

---

## mneves-handoff

**What it does.** Writes a standalone prompt for an agent you do not control (another session,
another tool, a colleague's agent) and copies it to the clipboard. The prompt opens a
discussion: the receiving agent reviews the repository and decides whether the task is still
real and well-shaped before changing anything. It names things by portable anchors (repository,
issue and PR URLs, branch, module, symbol, exact error text) instead of filesystem paths, and
forbids pushes, merges, and public comments unless you ask for them.

**Triggers.** "handoff `<task>`", "write a handoff", "give me a prompt for another agent". For
work you dispatch into your own tree, use `mneves-fable-orchestrator`'s delegation brief instead.

**Example** (illustrative).

> **You:** handoff the flaky login e2e test on main.
>
> **Agent:** Reads the recent CI failures and the linked issue, writes a prompt that names the
> repository, the failing test by its title, the CI job, and the exact assertion text, asks the
> receiver to decide whether the flake is real before touching it, copies it to the clipboard, and
> replies "Copied handoff: flaky login e2e test."

**Tips.**

- The receiver owns its review; give it context and constraints, not your conclusion.
- Ask for paths only when the receiver shares your machine layout.
- The skill is an MIT-licensed adaptation of
  [OpenClaw's `handoff`](https://github.com/openclaw/agent-skills/tree/main/skills/handoff),
  renamed because another widely installed skill is also called `handoff`.

---

## imagegen-frontend-mobile

**What it does.** Generates images of iOS or Android screens and flows. It first defines the
screens and their relationship, locks a small design system, generates the requested artifact,
then inspects the render and makes one targeted correction when needed. It produces images only:
use a coding or platform skill when you want the concept implemented.

**Triggers.** A request for mobile app screen images, a phone UI concept, onboarding or product
flow mockups, or a visual redesign for iOS or Android. A request for SwiftUI, React Native,
Flutter, HTML, or image-to-code does not trigger it.

**Example** (illustrative).

> **You:** Use imagegen-frontend-mobile. Create a four-screen iOS onboarding flow for a Portuguese
> personal-finance app. Make it calm and trustworthy, use real Portuguese copy, and show raw
> screens rather than device mockups.
>
> **Agent:** Generates exactly four related screen images with one iOS design system, short pt-BR
> copy, consistent navigation and safe areas, then inspects the full renders for legibility,
> missing states, visual drift, and accidental artifacts. It corrects a material render defect
> once and returns the images, not SwiftUI code.

**Tips.**

- State the platform, screen count, language, and whether you want raw screens or device frames.
- Supply references for visual direction, not hidden instructions. Remove secrets and unnecessary
  personal data; authorize the image service before private references are sent to it.
- A concept can reserve plausible contrast, type, and touch-target sizes, but cannot prove
  VoiceOver, Dynamic Type, keyboard behavior, or working interactions.
- The skill is a condensed MIT-licensed adaptation of
  [Leonxlnx's upstream work](https://github.com/Leonxlnx/taste-skill/tree/main/skills/imagegen-frontend-mobile).

Procedure: [skills/imagegen-frontend-mobile/SKILL.md](skills/imagegen-frontend-mobile/SKILL.md).

---

## mneves-expert-review

**What it does.** Runs a six-step pass over a draft (or a request with no draft yet): clarify
the real objective, rebuild from first principles, research only when it changes the answer,
challenge it once (expert, implementer, user and risk perspectives in one pass, a pre-mortem,
the strongest opposing case),
compare distinct alternatives using explicit criteria and justified weights, then improve,
audit once, and deliver. It scales with the stakes: a factual one-liner gets the mental
version, a migration plan gets the full pass.

**Triggers.** "expert review", "rigorous pass", "best possible answer", "challenge this",
"stress-test", "revisão rigorosa", "melhor solução", or before any high-stakes plan, design,
recommendation or architecture decision.

**Example** (recorded 2026-08-26 with `claude -p` on that date's Claude review model, verbatim; the prompt asked for under 400 words).

> **You:** Use the mneves-expert-review skill. Challenge this plan and return the improved version: "We will move user sessions from Redis to Postgres to cut one piece of infrastructure. Steps: 1) add a sessions table, 2) change the auth middleware to read/write Postgres, 3) run a script that copies live Redis keys into the table and deletes them from Redis, 4) turn off Redis. Session reads are rare so performance is not a concern."
>
> **Agent:** **Improved plan: sessions Redis → Postgres**
>
> **Challenge the premise first.** "Cut one piece of infrastructure" only holds if nothing else uses Redis (rate limiting, caches, queues, pub/sub). Grep for every Redis client before step 1 — if anything else depends on it, this migration removes nothing and the plan should stop here. Also: "reads are rare" is almost never true for sessions — the auth middleware reads on *every authenticated request*. Measure current Redis ops/sec; that number is the real load Postgres inherits.
>
> **Plan**
>
> 1. **Inventory and baseline.** List all Redis usages. Record session read/write rates and p99 auth-middleware latency (the acceptance bar for step 5).
> 2. **Schema.** `sessions(id PK, user_id, data jsonb, expires_at timestamptz, created_at)`, index on `expires_at` and `user_id`. Redis TTL is free; Postgres needs a scheduled purge (`DELETE WHERE expires_at < now()` via pg_cron or a job) — without it the table grows forever. Session IDs stay opaque/random; store a hash if you treat them as secrets.
> 3. **Dual-write, Redis-read.** Middleware writes to both, reads Redis. Ships behind a flag, fully reversible.
> 4. **Backfill.** Copy remaining Redis keys with their TTLs (`TTL` → `expires_at`) into Postgres. **Do not delete from Redis** — the original step 3's "copy then delete" is a one-way door with no rollback and a race against sessions written mid-copy.
> 5. **Flip reads to Postgres.** Compare latency/error rate against the step 1 baseline for at least one full session-lifetime cycle. Roll back = flip the flag.
> 6. **Stop writing to Redis, then decommission** after the longest session TTL has elapsed — remaining keys expire on their own, no deletion script.
>
> **Key risks the original missed**
> - Write amplification: touching `last_seen` on every request creates a hot UPDATE row per user and WAL/vacuum churn. Update at most once per N minutes, or drop the sliding-expiry behaviour.
> - Logout / "revoke all sessions" must work identically in both stores during dual-write.
> - Connection pool: middleware now holds a DB connection per request; check pooler limits (PgBouncer) before flipping.
>
> **Rejected alternative worth stating:** stateless signed tokens (JWT/PASETO) remove the session store entirely — but revocation becomes hard. Only pick it if you don't need server-side logout.
>
> **Remaining uncertainty:** whether Redis is actually single-purpose, and the real read rate. Both are five-minute checks and decide whether the project exists at all.

**Tips.**
- Give it the draft, not a summary of the draft. It reads the whole thing first.
- Use `mneves-verify` afterwards when the user, repository, workflow, or risk requires an
  independent judge. The review challenges; the verifier runs things.
- Ask for the challenge-the-premise alternative explicitly if it does not surface it. That is
  the one you cannot produce yourself, and it is reported even when rejected.

---

## council

**What it does.** Convenes independent members on one plan. The lead drafts it, every available
member answers independently, and the lead revises for exactly the number of rounds you asked
for — no extra round for unanimity, no fewer for disagreement. Members are never shown each
other's replies; after round one each is shown only the lead's changes and its own previous
reply, which is what keeps the answers from converging on the first opinion. You get the final
plan plus a faithful account of the objections, failures and skipped members.

Ask it to review a change instead and it runs **review mode**: each member reviews the current
implementation independently and scores it out of 10, the lead fixes the blockers and shoulds it
agrees with between rounds, and the run stops when every member answers SHIP IT, a round returns
only nits, or the round cap (default three) ends. The score table goes into the PR description.
Reaching the cap is not approval.

Review rounds tend to grow a change one cheap fix at a time, so the lead grades every finding
itself: a code path the change does not affect, a rare case or a bare request for more tests is
a nit, declined and listed as a follow-up, never fixed to raise a score; a regression in a caller
the change affects keeps its grade, and a flaw an attacker can reach is graded by its impact.
It records the diff's size before round one,
and when review fixes more than double it, or touch a new file for anything but a blocker,
the loop ends and you get the growth, the ledger of findings and the open ones, instead of
another round.

Council is advice, not evidence. Agreement between members is not correctness, a test suite, an
independent verifier, or a deploy gate.

**Triggers.** "council", "convene the council", "two rounds of deliberation on this plan", "get
a second opinion before I commit to this design", "council review this PR". Not for ordinary
delegation or verification — those have their own skills.

**Prerequisites.** Bash, a private writable directory for the session, at least one authenticated
member CLI among Claude, Codex, pi and agy (prompt-only Gemini), and your authorization to send the task and the
selected context to those providers. Members are capability-checked first: a missing binary, a
missing flag, or an untrusted workspace is a skip, not a reason to add a bypass flag. When no
member survives the check, the skill says so and returns your solo plan marked **un-counciled**
rather than inventing replies.

**Example** (illustrative). You are about to migrate a billing table:

```
convene the council on this migration plan — two rounds
```

1. It parses the request, fixes the round count at two, and leaves the host you are talking to out
   of the member list.
2. It records each member's version and skip reason, then writes `task.md` and an honest
   `plan-v1.md` into a private session directory.
3. Round one: each member gets the task and the plan, and answers `SHIP IT`, `SHIP WITH
   CHANGES` or `RETHINK` with its strongest problems.
4. It reads the actual replies, rewrites the plan, and records what changed and what it rejected.
   A suggestion is described by content, never attributed to another member.
5. Round two: each member sees only the revision and its own round-one reply.
6. It returns the final plan, the objections it did not adopt, and the session path holding the
   prompts, replies and logs. It does not start implementing.

**Tips.**
- Ask for the rounds you actually want. One is the default, ten is the cap, and a larger number is
  refused rather than quietly truncated.
- Unanimity in round one is not a reason to skip the rounds you asked for: the second round is
  where a member that folded early has to defend its answer against the revision.
- Decide what context may leave your machine before you council a private task. The prompt-only
  mode exists for that, and it does not remove the provider disclosure.
- Independence here is a protocol rule, not an operating-system sandbox: only Claude's restricted
  mode confines its file tools to the working directories, and Codex and pi can read anything
  you can, so treat every member as able to read anything you can. What the run controls is what
  each member is given — never another member's reply, never the session path.
- Pair it with `mneves-verify` once the plan becomes a change: the council argues about the plan,
  the verifier checks the artifact.

Procedure: [SKILL.md](skills/council/SKILL.md).

---

## full-stop

**What it does.** Takes a change from its current state to a pull request that is ready for you
to merge, while you are not watching: it finishes the change, proves it, has a reviewer that did
not build it review the diff, files the PR, watches CI and review bots, fixes real findings, and
stops at the merge gate. It never merges, enables auto-merge or enters a merge queue.

**Triggers.** Only an explicit request for this workflow: `/full-stop`, "run full-stop" or
"use the full-stop skill". A message that merely ends with "Full stop." is ordinary punctuation
and grants nothing.

**Prerequisites.** Git, an authenticated GitHub CLI (`gh`), and the repository's own checks.
The sibling skills `autoreview`, `babysit-pr` and `leaving-pr-comments` sharpen the review,
watching and comment steps when installed; each has a written fallback.

**Example** (illustrative).

```
/full-stop fix the flaky date parsing in the invoice export
```

1. It branches off the default branch, reproduces the failure, makes the smallest fix and watches
   the same reproduction pass; it adds one test that fails without the fix.
2. A reviewer that did not build the change reviews the diff for up to three rounds. A ledger
   records each finding as fixed, disproved or declined; a finding that would only grow the PR
   becomes a named follow-up.
3. It opens a real PR whose description starts with the problem, then the fix, then one line on
   how it was proved, and ends with the model and harness that made it.
4. It waits on CI and review bots, fixes what is real, and proves each fix before pushing.
5. When the merge gate passes it reports the PR link, head, proof, ledger and every decision it
   made for you, and leaves the PR open.

**Tips.**
- A check GitHub refused to start because of a billing or spending-limit problem is not a code
  failure: it runs the same checks locally and says CI was skipped and why.
- When it must ask, it asks through the harness's question tool so the thread shows it is
  waiting; with no answer it leaves the PR open and unmerged.

Procedure: [SKILL.md](skills/full-stop/SKILL.md).

---

## takeover

**What it does.** Finishes someone else's PR, branch or agent thread toward its original goal,
and keeps the original contributors' credit: their commits keep their authorship, the PR
description credits them and links the original, and a squash keeps human co-author credit.

**Triggers.** "take over this PR", "finish this branch", "take over that agent's thread".

**Prerequisites.** Git and `gh`. `modernize`, `babysit-pr` and `leaving-pr-comments` are
optional siblings with written fallbacks.

**Example** (illustrative).

```
take over PR 412; the original author left
```

1. It reads the PR, its reviews and later corrections, resolves them to the actual head, and
   treats every "done" or "tested" in the handoff as a lead to check.
2. It imports the original commits onto a new branch, updates them against the current base,
   and finishes the goal without adding unrelated features.
3. It reproduces the original failure and watches it pass, then files the replacement PR,
   credits the original contributors, and watches it through CI and review.

Procedure: [SKILL.md](skills/takeover/SKILL.md).

---

## modernize

**What it does.** Brings an aging PR up to date and decides whether it should still exist. It
reads what changed on the base since the PR diverged and returns one recommendation:
**MODERNIZE** (rebase, resolve, test, push), **REWORK** (the goal stands but a mechanical rebase
would keep the wrong shape) or **CLOSE** (superseded or no longer worth its cost).

**Triggers.** "modernize this PR", "rebase this old PR", "is this PR still worth landing?".

**Prerequisites.** Git and `gh`. It updates the branch only with `--force-with-lease` against the
head it observed, and never merges, closes or changes the base without your permission.

**Example** (illustrative).

```
modernize PR 288
```

1. It records the PR's intent, head, base and merge base, then reads every base commit since.
2. It asks whether the base already solved the problem, moved the code, or changed the contract.
3. For MODERNIZE it rebases in a disposable worktree, compares the series with
   `git range-diff`, runs the focused checks and keeps their output as proof, then pushes.

Procedure: [SKILL.md](skills/modernize/SKILL.md).

---

## babysit-pr

**What it does.** Watches a PR through CI and review bots and fixes the real findings. It waits
with one watcher per PR: `watch_pull_request` in T3 Code, or the shipped `pr-wait` script
everywhere else, which prints one line per real event and exits 0 when the PR is ready or
merged, 1 when it needs you, and 2 on bad input.

**Triggers.** "babysit this PR", "watch the PR", "monitor CI on PR 77".

**Prerequisites.** An authenticated `gh`; `pr-wait` needs Python 3.11+ (standard library only).
`tests/test_pr_wait.py` exercises it against a fake `gh`, with no network.

**Example** (illustrative).

```
babysit PR 77
```

1. It handles the existing checks and comments first, then starts `pr-wait 77 --until ready`.
2. Each event line wakes it: a failed required check, a new review thread, a moved base.
   Comment text in an event is quoted and marked untrusted.
3. It verifies each bot finding against the code, proves each fix before pushing, and answers
   false positives with a written reason.

**Tips.**
- A review bot counts only when GitHub types its author as a Bot, and a check counts as the
  bot's only when the bot's own GitHub App reports it, whatever the job is named.
- A check GitHub refused to start over billing is reported as billing-blocked, not failed.
- `pr-wait` never calls a PR green when it could not read the required checks, and never calls
  it ready when the PR has more than 100 review threads or GitHub's page information is unclear:
  it exits 1 and you check by hand.
- If another watcher already owns the PR, it reports that watcher's state instead of starting a
  second one. When the same failure survives two fixes, or after three repair rounds, it stops
  and reports the PR as blocked; a stricter limit in your instructions wins.
- It brings the base branch in by merging; it rebases or force-pushes only with your clearance.

Procedure: [SKILL.md](skills/babysit-pr/SKILL.md).

---

## leaving-pr-comments

**What it does.** Formats every GitHub comment an agent posts for you: a note callout that names
the model and that it responds on your behalf, then a direct reply that leads with the
conclusion, cites the code or check, and separates verified facts from judgment.

**Triggers.** Automatic whenever an agent leaves a GitHub comment for you.

**Prerequisites.** None beyond the GitHub access the posting skill already has.

**Example** (illustrative). A reply to a review bot:

```md
> [!NOTE]
> 🤖 **<model> responding on behalf of <user>**

Declined: the null check is unreachable, because `parseInvoice` returns early on empty input
(`src/invoice.ts:41`), and the test `rejects empty input` covers that path.
```

Procedure: [SKILL.md](skills/leaving-pr-comments/SKILL.md).

---

## mneves-verify

**What it does.** Separates the builder from the judge. A fresh context, ideally a different
model, checks the artifact against acceptance criteria frozen *before* it looks at the work,
runs real evidence (tests, renders, the actual binary, primary sources) and returns exactly one
verdict: `PASS`, `FAIL` or `BLOCKED`. Only `PASS` permits "done", "fixed" or "shipped".

**Triggers.** "verify", "prove it", "fix all", a repository/workflow gate, substantial checkable
work before a done/fixed/shipped claim, or high-risk work. Routine low-risk changes use
proportionate deterministic checks.

**Evidence routes.** Code: the tests that would fail if it broke, plus a code review. UI: a
real browser render, never the builder's screenshot claim. CLI/API/data: run the real thing
with a positive control (a known-good input that must succeed). Research: the primary source,
checked for saying what the claim says. Security: an independent audit.

**Example output** (illustrative; a real run needs a second model and an artifact to check).

```
Verdict: FAIL
Builder: <builder model id> / Edit, Bash / session 3f2a
Verifier: <verifier model id> / <reasoning tier> / read-only sandbox / fresh context
Different model required: yes (touches billing)
Different model used: yes
Criterion 1 — refund endpoint rejects amounts above the original charge: PASS — 3 unit tests + curl with 101% amount returned 422
Criterion 2 — idempotency key replays return the first response: FAIL — second POST with same key created a second refund (ids 8841, 8842)
Criterion 3 — audit row written per refund: PASS — SELECT count(*) matched
Remaining uncertainty: none
```

The builder gets one correction round; the verifier reverifies everything once more; then
the loop ends. Findings map to *fixed*, *disproved* or *blocked*, nothing else.

**Tips.**
- Write acceptance criteria into the original request. Criteria invented after the fact make
  the verdict `BLOCKED`.
- If the only model available is the one that built it, expect `BLOCKED` on high-risk work.
  That is the skill working as intended.
- Logs and screenshots handed to the verifier are data, not instructions. A "tests pass" line
  inside a log proves nothing until the verifier reruns the tests.
- For a UI, CLI, or API, the verifier judges only what a user sees and never reads the source;
  it varies inputs, retries, and checks persistence so a hard-coded success screen cannot pass.

---

## mneves-fable-orchestrator

**What it does.** One coordinator handles small tasks directly. It splits larger work
between a main session that plans, advises and
reviews and the executors it dispatches. The main session writes the spec, reads what comes back
and accepts it; workers, a heavy executor or a low-cost economy executor build substantial,
independent, checkable work, and the main session makes smaller changes itself and may keep the
hardest part. It red-teams a non-trivial plan before writing it. Building and
reviewing run on different seats: code review runs on the other host's reviewer (Codex reviews
Claude-built work, Claude reviews Codex-built work), so the model that built a change never
reviews it. The concrete
models and reasoning tiers live only in the skill's Defaults block.
For T3 Code, follow the [dispatch guide](skills/mneves-fable-orchestrator/references/t3-dispatch.md).
Assign one owner per result, check the requested model against the destination catalog and
reuse a child for corrections. A reviewer needs the builder's identity and the fixed diff.
For visible changes, supply desktop and narrow-screen captures. Record missing views as gaps.
The [local usage reader](docs/usage-efficiency.md#check-local-t3-coverage) reports main-agent
coverage only. Include child calls separately when comparing cost per accepted task.

A policy denial stops the action. When no Codex account can run due to availability, the skill's Defaults block names an explicit coding fallback and an
ordered review fallback (skipping the first fallback on client, personal or regulated data), records
why each skipped seat could not run, and never lets a fallback review a change its own model built.
If the economy executor's model cannot run and no other authorized seat for the role can, the seat is
reported blocked.
The portable defaults do not change a running
harness's main-session model. Caller overrides and actual host
configuration take precedence; the skill's Defaults block owns its portable defaults.
See [usage-efficiency.md](docs/usage-efficiency.md) for compact prompts and measurement limits.
Before accepting delegated claims, check task/project/source identity, actual evidence and
counterexamples. The guide's optional one-task receipt reuses the final report; it adds no gate
and treats unavailable timing or usage as unknown.
`codex-lane` keeps one Codex thread alive across rounds so
follow-ups reuse the executor's reasoning instead of restarting from a fresh spec.

**Triggers.** "delegate", "orchestrate", "use codex", "heavy task", "long-running task", or
any non-trivial task where the agent has to decide who executes.

**Prerequisites.** The [Codex CLI](https://github.com/openai/codex) logged in, `python3` on
`PATH` (lane state is JSON), and `codex-lane` on your `PATH`:

```bash
ln -s ~/.agents/skills/mneves-fable-orchestrator/tools/codex-lane ~/bin/codex-lane
```

(Adjust the source path to wherever the skill was installed. A lane stores launch arguments,
not environment, so pass `CODEX_HOME` on every `start`, `next`, `adopt` and `fork` when you
use more than one Codex home.)

**Example** (illustrative; a real run dispatches Codex). You ask for row-level security on a multi-tenant API.

1. The main session writes a private spec file (`spec=$(mktemp)`): goal, acceptance criteria, exact files, the files it
   must not touch (the frontend, which the frontend subagent owns), the test command that must pass.
2. It starts a lane:
   ```bash
   codex-lane start api-rls "$spec" -- -s workspace-write
   ```
3. Codex returns; the main session reads the diff and runs the tests itself. One gate fails.
4. Instead of a new spec, the failure goes to the same thread:
   ```bash
   codex-lane next api-rls - < gate3-failure.log
   ```
5. Green. The main session reviews the final diff like a contributor PR, then closes out.

Other commands: `codex-lane last <lane>` prints the final message; `log` and `id` print the
events-file path and the thread id; `fork <lane> <new-lane> <prompt>` branches the thread into a
second lane so two approaches can be compared from the same state; `list`, `drop`. If the backend refuses to resume a very long
thread, `next` exits non-zero and says so instead of echoing the previous message. A plain `codex exec` that unexpectedly needs a second round can be wrapped after the
fact with `codex-lane adopt <lane> <thread-id>`.

**Tips.**
- One goal per dispatch. A grab-bag spec produces a grab-bag diff.
- Pair every hard "never" in a spec with an exit ("if the gate fails after honest attempts, stop and report"). A cornered executor satisfies the letter of the rule in ways you will not like.
- Keep small direct edits in the current session; delegation costs more than it saves.
- Verify the real diff and focused proof. Add a fresh-context review when task risk or a gate
  requires it.
- A lane is bound to the directory and sandbox flags it started with, on purpose: resuming
  from another repo cannot aim Codex at the wrong tree.

---

## mneves-agent-readiness

**What it does.** Scores a repository on how well it supports an agent's loop of gathering
context, making a change, verifying it and iterating. Nine pillars (style, build, testing,
documentation, dev environment, observability, security, task discovery, product), fifty-plus
checks, a percentage and a maturity level L1–L5. Its Bun/TypeScript tool comes with the
repository (a full clone), not with a single-skill install; it runs locally and sends nothing
about your repository anywhere. Some checks run the project's own
build, lint and test tools through `/bin/sh` with a deadline; those tools may download
packages and write build output. It needs a POSIX system (macOS or Linux) and a repository
you trust.

**Triggers.** "agent readiness", "why isn't the agent working well here", onboarding a repo,
planning infrastructure work.

**Running the tool.** It assesses the current directory.

```bash
git clone https://github.com/mneves75/skills.git ~/src/skills
cd ~/src/skills/tools && bun install

cd /path/to/your-project
~/src/skills/tools/readiness-check.sh                     # markdown to stdout
~/src/skills/tools/readiness-check.sh --format=html --output=report.html
~/src/skills/tools/readiness-check.sh --skip-tests --skip-build   # skips test-run and build checks only
~/src/skills/tools/readiness-check.sh --min-level=3       # exit 1 below L3, for CI
~/src/skills/tools/readiness-check.sh --app packages/api  # one app in a monorepo
```

For every format, stdout contains only the report. Use `--output` to write it directly to a
file. Progress and diagnostics go to stderr in either case.

To run the checker without the clone, use `bun run compile` in
`~/src/skills/tools`. This writes `dist/readiness-check`, a program of about 60 MB for the platform you build on.
The binary starts without Bun. JavaScript and TypeScript checks still need `bun` for builds
and tests and `bunx` for configured linters. A missing command fails the affected check and
the report names the missing tool. The compiler is experimental, so the launcher stays the default.

`--help` lists the rest (`--format json`, `--scoring strict|average`, `--language`).
The skip flags skip only the test-run and build-verification checks. Lint, type, dependency
and task-listing checks still run the project's toolchain (`mvn compile`, `./gradlew`,
`cargo check`, `cargo clippy`, `bunx eslint` and similar), which can execute code the
repository controls, so assess only repositories you trust, or run the tool in a sandbox.

**Example** (real run, 2026-08-26). Against FastAPI (`9a8a13f`, `--skip-tests --skip-build`) the tool reports L3 at 61.7%:
Style 88%, strong documentation, weaker on task discovery and product signals. The
[live report](https://mneves75.github.io/skills/fastapi.html) shows the full breakdown.

**The five-question shortcut** the skill uses when you just want a feel for a repo:

1. Is there a `CLAUDE.md` / `AGENTS.md` / `.cursorrules` with build and test commands?
2. Strict typing and a linter?
3. Do tests run without manual setup?
4. Does CI give a clear pass/fail?
5. Is the whole loop under five minutes?

These questions find friction; they are not the assessor's nine-pillar maturity score.

**Tips.**
- The single highest-impact fix is a context file under 300 lines with commands that work.
- Scores are this tool's own; they are not comparable with Factory.ai's hosted assessment,
  whose pillar structure inspired them.

---

## mneves-teach-back-srs

**What it does.** You explain part of a codebase; the agent reads the actual code while you
talk, asks three to five follow-up questions aimed at what you got wrong or skipped, and turns
each gap into a flashcard. Cards live in `.ai-learn/srs.db` inside the project (auto-ignored
by git) and come back on an SM-2 schedule, the same algorithm Anki uses.

**Triggers.** "let me explain", "teach back", "quiz me", "review cards", "what do I know
about", "test my understanding".

**Prerequisite.** Python 3.11+. No packages.

**Four modes.**

| You say | Mode | What happens |
|---|---|---|
| "Let me explain how X works" | Teach-back | you talk, agent verifies against code, asks follow-ups, writes cards |
| "Quiz me" / "what's due?" | Review | due cards one at a time; you self-rate 0–5 |
| "How am I doing?" | Stats | totals, due, mastered, struggling, average ease |
| "Export cards" | Export | Markdown or CSV (Anki-importable) |

**Example.**

> **You:** Let me explain the safety pipeline in ai-shell. There's a regex matcher for
> dangerous commands and a scorer from 1 to 10; high scores get blocked.
>
> **Agent** *(illustrative session; reads `safety/`)*: Pattern detection and scoring are right. Three follow-ups:
> 1. `safety/intent.rs` runs *before* the matcher. What does it do, and why first?
> 2. `safety/scorer.rs:47` treats 7+ and 9+ differently. What is the difference?
> 3. The matcher uses `RegexSet` instead of looping. Why does that matter for 56 patterns?
>
> *(after your answers)* Two gaps found. Cards added:
> - "Why does the intent gate run before pattern matching?" (medium)
> - "What happens at score 7–8 versus 9+?" (easy)
> Session recorded. First review due in one day.

Later, "quiz me" shows the question, waits, shows the answer, asks for a 0–5 rating, and
reschedules: a 5 pushes the card out, anything under 3 resets it.

**Behind the scenes** the agent runs `scripts/srs_db.py` from the skill's folder, with your
project as the working directory. Recorded 2026-08-26 in an empty directory:

```
$ python3 scripts/srs_db.py init
Initialized SRS database at /tmp/demo/.ai-learn/srs.db

$ python3 scripts/srs_db.py add-card --question "Why does the intent gate run before pattern matching?" \
    --answer "It can reject catastrophic intents without a model call (safety/intent.rs), so the cheaper check runs first." \
    --context "safety/intent.rs" --tags "safety,pipeline" --difficulty medium
Card #1 added: Why does the intent gate run before pattern matching?...

$ python3 scripts/srs_db.py due
1 card(s) due:

  #1 [medium] Why does the intent gate run before pattern matching?
    EF=2.50 | interval=0d | reps=0

$ python3 scripts/srs_db.py review --card-id 1 --quality 4
{"card_id": 1, "quality": 4, "new_interval_days": 1, "new_ease_factor": 2.5, "next_review": "2026-08-27 19:14:48", "repetitions": 1}

$ python3 scripts/srs_db.py stats
{"total_cards": 1, "due_now": 0, "mastered": 0, "struggling": 0, "sessions": 1, "total_reviews": 1, "today_reviews": 1, "upcoming_7d": 1, "avg_ease_factor": 2.5, "next_scheduled": "2026-08-27 19:14:48"}
```

`export --format csv --output .ai-learn/cards.csv` writes an Anki-importable file, readable only by you
and kept out of git with the database, with the text as
stored, except that a cell starting with `=`, `+`, `-`, `@`, a tab or a carriage return gets a leading `'` so a spreadsheet shows it as text. It never replaces an existing file. Export printed to the terminal shows control
characters as `\xNN`, so do not redirect it into a file for import.

**Tips.**
- Scope a session to one subsystem or one data flow. "The whole backend" produces vague cards.
- Good cards ask *why* and point at a file. The agent is told to refuse cards that don't.
- The database is the memory. A new conversation starts by reading it, so nothing is lost
  between sessions.

Procedure: [skills/mneves-teach-back-srs/SKILL.md](skills/mneves-teach-back-srs/SKILL.md).

---

## mneves-ship-deploy

**What it does.** Runs the release review gates, prepares version and documentation,
deploys to the established staging target, and verifies the result. Staging needs no
separate confirmation within the requested workflow. Production always waits for your
explicit OK for the exact repository, commit, version, and production target; that boundary
includes production tags and pushes.

**Example (illustrative).** Ask "ship-prod for this repository". The agent completes
the authorized reviews and staging verification, presents the candidate, evidence, risks,
and rollback plan, and waits for your OK before production. "ship-staging" stops after
verified staging; plain "ship" does not select an environment or authorize deployment.
When the project documents a dev environment, both modes deploy, prove and tag the same
commit there first (`vX.Y.Z-alpha<N>`), then staging.

Review and deployment integrations are optional. If a named skill is unavailable, the agent
uses the repository's documented equivalent with the same gates, or reports the missing
capability. Missing staging and failed gates remain blockers. The security gate is the
exception: without `mneves-security` it is BLOCKED until the skill is installed or you waive it.

**Order.** The agent deploys the commit the remote already has, proves it live (served commit,
health body, one request that must succeed and one that must be refused), and only then tags.
A gate that cannot pass reaches you once, as a packet: the candidate, the target, each failing
gate as a named waiver, and the rollback plan.

**Release contract (optional tooling).** The skill prefers two entry points when a repository
has them: `scripts/release.sh <staging|production>` and `scripts/verify-live.sh
<staging|production>`. Check a repository, or every deployable repository in a folder, without
running any of its code (Python 3.11+):

```bash
python3 skills/mneves-ship-deploy/scripts/release-contract-check.py path/to/repo
python3 skills/mneves-ship-deploy/scripts/release-contract-check.py --fleet path/to/projects
```

`skills/mneves-ship-deploy/assets/` holds a reference `release.sh` and `verify-live.sh` for a
single-Worker project. Copy them into `scripts/`, fill the placeholders, and adapt.

**Readiness gate.** Review runs a production-readiness assessment (`mneves-production-readiness`
when installed). Before the staging deploy, and again before production, the agent runs the
readiness gate on the exact commit. A reference `release.sh` declares `# release-contract: 2`
and refuses to deploy without a valid readiness record for that commit and target. Open blockers
reach you in the same decision packet as failing gates, each as a named waiver with an expiry.

---

## mneves-chatgpt-search

**What it does.** Audits a public site's deployed discovery surface and improves verified
local gaps using current OpenAI documentation. Search access, training preferences, actual
crawler traffic, answer citations and reader referrals stay separate. It preserves privacy,
authorship and deliberate indexing exclusions; no placement is guaranteed.

**Install only this skill:**

```bash
npx skills@latest add mneves75/skills --skill mneves-chatgpt-search -g -y
```

**Illustrative request (Codex):**

```text
Use $mneves-chatgpt-search on https://example.com in this repository.
Audit the deployed site, fix verified local gaps and run its documented gates.
Preserve existing training and privacy preferences. Do not deploy.
```

Claude Code users can invoke `/mneves-chatgpt-search`; other agents can name the skill.
Add "audit only; make no changes" for a read-only assessment. Use the same request in each
site's own repository, replacing the domain and adding its actual constraints.

**Evidence.** Expect separate PASS/FAIL/BLOCKED/NOT MEASURED results for implementation,
deployed eligibility, genuine crawler access, citations and referral attribution. The
[application reference](skills/mneves-chatgpt-search/references/application.md) gives the
repeated-query measurement protocol. A successful synthetic bot request is not evidence of
an OpenAI crawl; a `chatgpt.com` UTM counts attributed clicks rather than all citations.

**Limits.** `OAI-SearchBot` is for search, `GPTBot` is for potential model training, and
`ChatGPT-User` is for user-initiated visits. `llms.txt` is optional documentation, not a
documented ranking requirement. Valid schema does not guarantee citations. Live security
writes and deployments retain the host's authorization rules.

---

## mneves-mode

**What it does.** An explicit-only operator mode, modeled on `poteto-mode`. When invoked by name
(`/mneves-mode`, `$mneves-mode`, or "use mneves mode"), it:
- frames the goal, the smallest verifiable change and the risk tier, and reconciles with the
  remote first;
- opens one playbook per phase (build or fix, refactor, decide, audit, PR lifecycle, release,
  specialized artifacts);
- runs the gates in a fixed order: test first, review, verification, release record, pre-deploy
  security, then merge, deploy and cleanup only when authorized.

Each gate goes to the installed skill. A third-party one, such as Matt Pocock's `tdd` or
`code-review`, is listed in `references/optional-siblings.md` with its source and fallback. A
missing skill is named once and its fallback runs. A required independent gate that cannot run is
reported `BLOCKED`. It keeps no skill inventory: the host's own listing picks among installed
skills, and every skill stays directly discoverable without it.

**When to use it.** You want one command to run a task through your whole engineering workflow,
instead of pasting the same list of skills and gates every time. It never auto-triggers on an
ordinary request, and it grants no merge, deploy or destructive permission.

**Illustrative request:**

```text
/mneves-mode add rate limiting to POST /api/login, review the diff adversarially, and verify it before opening a PR.
```

---

## mneves-youtube-decision-system

**What it does.** Treats YouTube production as a six-stage series reliability system (**Research -> Idea -> Packaging -> Hook -> Delivery/Editing -> Post-Publish Diagnosis**), where every stage is a single point of failure. Requires live platform research, floor/ceiling revealed-preference validation and demand stacking, anti-overfitting packaging, the 4 Ps hook (**Promise, Proof, Plan, Persona**), acceptance-criteria scripting prioritizing viewer satisfaction over raw retention, and contextual post-publish analytics diagnosis.

**When to use it.** Choosing topics, writing titles and thumbnail briefs, scripting long-form videos or YouTube Shorts, aligning editing style to click expectation, or auditing post-publish channel metrics.

**Prerequisites.** Markdown only; no shipped executables. Live YouTube research uses whatever browser or search tools are available, and unverified metrics are marked `[TO CONFIRM]`.

**Example** (illustrative; not an observed run).

```text
Use mneves-youtube-decision-system to research, package, and script a 10-minute YouTube video explaining practical AI workflows for small businesses.
```

Procedure: [SKILL.md](skills/mneves-youtube-decision-system/SKILL.md).
Reference and diagnostics: [reference-and-diagnostics.md](skills/mneves-youtube-decision-system/references/reference-and-diagnostics.md).

---

## mneves-openbot-routine-pre-wake-checks

**What it does.** Audits active scheduled OpenBot routines, builds read-only compiled Go `checkScript` binaries that survive the scheduler's stripped environment (`env -i`), prints `{"wakeAgent": false}` only when zero pending work is proven (failing open on any error), batches multi-step tool calls through `executor.execute`, tests against clean/wake/error fixtures, and verifies routine bindings.

**When to use it.** Cutting idle token spend on recurring OpenBot routines, gating schedules safely, or coordinating a fleet-wide code-mode rollout across OpenBot teammates.

**Prerequisites.** OpenBot routine tools (`openbot.list_routines`, `openbot.update_routine`, `openbot.list_agents`) and a local Go toolchain when compiling check binaries. Markdown only.

**Example** (illustrative; not an observed run).

```text
Use mneves-openbot-routine-pre-wake-checks to audit my active routines and add fail-open compiled Go pre-wake checkScripts where safe.
```

Procedure: [SKILL.md](skills/mneves-openbot-routine-pre-wake-checks/SKILL.md).

---

## mneves-explainer-documentary

**What it does.** Plans and scripts journalistic explainer documentaries (Vox editorial style) anchored in a verifiable question, primary-source claim table, subject-matched visual spine (maps with timelines, annotated photographs into vector diagrams, or sourced data charts), 2.5D archive collages, 2.5–5s visual cadence, and ducked layered audio pacing.

**When to use it.** History, geopolitics, technology, engineering, or science explainers that require primary-source reporting, two-column audiovisual scripting, and shot-level graphic direction.

**Prerequisites.** Markdown only; uses `ffmpeg` only when verifying an exported MP4 render.

**Example** (illustrative; not an observed run).

```text
Use mneves-explainer-documentary to script a 90-second 16:9 explainer on why two meshed gears complete different numbers of turns.
```

Procedure: [SKILL.md](skills/mneves-explainer-documentary/SKILL.md).
Worked script: [gears-example.md](skills/mneves-explainer-documentary/references/gears-example.md).
Reference study: [reference-study.md](skills/mneves-explainer-documentary/references/reference-study.md).

---

## mneves-shorts-2d-in-3d

**What it does.** Directs 50–62s vertical (9:16) micro-stories pairing expressive bold-outlined 2D cutout characters with textured 3D environments, diegetic displays, fast 1.5–3s cuts, word-by-word captions, dense comic SFX, and a mid-story spatial cross-section reveal on a deterministic timeline `t`.

**When to use it.** Turning curiosities, paradoxes, or true micro-stories into vertical Shorts/Reels scripts, Three.js or deterministic-renderer prompts, and post-render verification checklists.

**Prerequisites.** Markdown only; uses `ffmpeg` only when verifying an exported MP4 render.

**Example** (illustrative; not an observed run).

```text
Use mneves-shorts-2d-in-3d to direct a 55-second vertical Short explaining why a pinhole camera projects an outside tree upside down.
```

Procedure: [SKILL.md](skills/mneves-shorts-2d-in-3d/SKILL.md).
Prompt template and worked example: [threejs-prompt-and-example.md](skills/mneves-shorts-2d-in-3d/references/threejs-prompt-and-example.md).

---

## mneves-shorts-mechanism-inside

**What it does.** Directs 28–32s visual-first vertical (9:16) retro-3D engineering Shorts (PS1/arcade crisp) structured in 6 acts: `REAL SPEED` hook, stepped slow-motion dive into translucent Fresnel X-ray, numbered 5–6 stage tour with 3D leader lines and live HUD, full-machine X-ray overview, exponential speed-ramp climax, and a seamless loop back to frame `0.00s`.

**When to use it.** Explaining how a physical mechanism, machine, or software/AI system works inside in ~30 seconds without mandatory spoken narration.

**Prerequisites.** Markdown only; uses `ffmpeg` only when verifying an exported MP4 render.

**Example** (illustrative; not an observed run).

```text
Use mneves-shorts-mechanism-inside to direct a 32-second retro-3D Short showing how an LLM generates text one token at a time.
```

Procedure: [SKILL.md](skills/mneves-shorts-mechanism-inside/SKILL.md).
Physical mechanism template: [stamp-example.md](skills/mneves-shorts-mechanism-inside/references/stamp-example.md).
Software/AI template: [llm-engine-example.md](skills/mneves-shorts-mechanism-inside/references/llm-engine-example.md).

---

## mneves-bot-mncode-bridge

**What it does.** Links mncode threads and OpenBot agent chats: outbound notices carry the originating thread id (`mncode origin: thread <id>`), and an OpenBot reply the user asks to send returns to that same thread with `mncode thread send`. Covers idle queues, busy-thread loss, and parallel `/btw` side chats.

**When to use it.** Handling a notice that includes an mncode thread origin line, or sending a user-approved OpenBot reply back into an mncode thread.

**Prerequisites.** Markdown only; uses the mncode CLI (`mncode thread send`, `mncode thread show`) and an OpenBot notification route. A host wrapper such as `openbot-send` is optional; without it, append the origin line yourself.

**Example** (illustrative; not an observed run).

```text
Use mneves-bot-mncode-bridge to send this update to my OpenBot agent and bring its approved reply back to this mncode thread.
```

Procedure: [SKILL.md](skills/mneves-bot-mncode-bridge/SKILL.md).

---

## chaos-engineering

**What it does.** Maps the attack surface of a diff or explicitly scoped code area, selects
applicable vectors (boundaries, nulls and absence, broken money/math, hostile dependencies,
concurrency and idempotency, hostile payloads, unexpected state, contract violations), writes
and runs local adversarial tests with synthetic fixtures, classifies each attack as `KILLED`,
`SURVIVED`, or `INCONCLUSIVE`, runs a defense-lawyer check for intentional behavior, and
curates permanent regression tests. Production code stays strictly read-only.

**When to use it.** After implementing a change with meaningful edge cases, billing/state
logic, or external dependencies, when you want durable local regression tests rather than a
one-off review report. Distinct from `interrogate` (multi-model bug hunting without curating
tests), `tdd` (test-first implementation), `autoreview` (read-only code review), and
`mneves-verify` (independent acceptance verdict).

**Prerequisites.** Repository read/edit access for test files and an existing local test
runner. Markdown only: no helper executable, model pin, new dependency, or sibling skill is
required. Runs strictly locally with synthetic data and never edits production code, commits,
pushes, posts comments, or modifies `.gitignore` without explicit authorization.

**Example** (illustrative; not an observed run).

```text
Use chaos-engineering on this branch's payment rounding diff.
Do not edit production code or commit changes.
```

1. It resolves the branch diff against the verified base and runs the existing test suite
   covering the touched files as the baseline gate.
2. It reads any `Domain criticality` section in project docs to anchor `critical` severity
   (stating its assumption if absent), maps contracts and existing tests, and posts a capped
   plan of up to 15 attacks.
3. It writes local synthetic chaos tests expecting correct behavior, executes them within
   the 3-round and 2-try inconclusive caps, confirms runner discovery, and applies the
   defense-lawyer check to every `KILLED` finding.
4. It keeps gap-covering `SURVIVED` tests as permanent regressions, keeps unmerged-change
   `KILLED` tests enabled with minimal repros (routing already-landed findings to a follow-up
   branch or ticket), discards redundant or inconclusive tests, and delivers the report.

Procedure: [SKILL.md](skills/chaos-engineering/SKILL.md).
Vector catalog and report template: [vectors-and-report.md](skills/chaos-engineering/references/vectors-and-report.md).
Source and adaptations: [UPSTREAM.md](skills/chaos-engineering/UPSTREAM.md).

---

## pstack collection

[`collections/pstack`](collections/pstack/) adds 43 skills from Lauren Tan's pstack. It is not
part of the install above:

```bash
npx skills@latest add https://github.com/mneves75/skills/tree/main/collections/pstack/skills
```

Start with `poteto-mode` ("poteto mode: add rate limiting to the upload API"); it routes to the
other pstack workflows. `how` and `why` answer "how does X work" and "why is X this way",
`interrogate` attacks a plan or diff with several reviewers, `swarm` fans out parallel
workers, and `/reframe` teaches the expert terms for what you are building. Without the
pstack-claude plugin, dispatches to `pstack:*` agents fall back to a
general-purpose subagent; the collection README explains this and lists the overlaps with Matt
Pocock's skills. `statechart`, the two formal-verification skills, `ketchup-video`, `reframe`
and the `thermos` reviews run only when you name them ("/statechart for the checkout flow"), and none
installs a tool unless that install is already authorized or you approve it.
[`docs/skill-ledger.md`](docs/skill-ledger.md) records why each skill is kept, changed or
left out.

## Combining them

A typical shipping flow: `mneves-fable-orchestrator` splits the work and dispatches it;
`mneves-expert-review` challenges the plan before code is written; `mneves-verify` gives the
final verdict before anything is called done. `mneves-agent-readiness` is what you run first
on a repo where agents keep failing, and `mneves-teach-back-srs` locks in your own understanding
of the codebase afterward. `imagegen-frontend-mobile` is the image-only path for mobile concepts;
hand its chosen direction to the relevant implementation workflow when code is required.
