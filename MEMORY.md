# MEMORY.md: mneves-skills

Curated project memory: goal, current state, decisions that still bind, and lessons that cost
something to learn. Daily detail lives in `memory/YYYY-MM-DD.md`; the shipped record lives in
`CHANGELOG.md`; the enforceable invariants live in `AGENTS.md` (canonical); this file does not
restate them.

## Goal

Ship tool-agnostic skills for AI coding agents. Each skill encodes a reusable
judgment-heavy procedure (model routing, spaced-repetition teaching, independent verification),
not a pile of scripts. The `tools/` readiness checker is the one concrete tool, and it exists to
measure whether a *target* codebase is ready for agents.

## Where things stand

- **3.3.2 candidate** links to the Portuguese CLAUDE.md builder and corrects the 3.3.1
  notes. The binding result belongs in the private gate records and annotated release tag.
- **3.3.1** (PRs #133 and #136, merge `54d327e`, tag `v3.3.1`, tree `8baa26c`, CI
  `52838624980`, Pages `52840548904`) preserves review severity for regressions in rarely
  used callers and includes Gemini in eligible Council sessions.
- **3.3.0** (PR #135, merge `101a0e8`, tag `v3.3.0`, tree `7589b95`, CI `52661705536`, Pages
  `52663216937`) adds standalone Apache-2.0
  `mneves-perf-cost-audit` (`27 -> 28` root skills, `34` catalog-eval cases, `14` hard `71`-skill
  cases, `7` baseline-delta cases); folds single-source delivery, measurement-honesty,
  flakiness-budget, synthetic-regression, and Chesterton's-fence rules into 7 existing skill files
  (`council` + 2 `gpt-6.3-astra` review rounds); folds `v3.2.0` into `docs/readiness/ledger.md`;
  keeps orchestrator Defaults verified on `2026-12-29`; updates `VERSION`/`README.md`; and
  regenerates `site/`. Binding results live in private gate records and the `v3.3.0` tag message.
- **3.2.0** (PR #134, merge `479b037`, tag `v3.2.0`, tree `a914c66`, CI `52605124207`, Pages
  `52607240932`): adds standalone Apache-2.0
  `mneves-interaction-polish` (`RT4EVCzqbpU`, hardened through `council` and 2 `autoreview` rounds;
  `26 -> 27` root skills, `32` catalog-eval cases); folds `v3.1.1` into `docs/readiness/ledger.md`;
  re-verifies orchestrator Defaults on `2026-12-29`; updates `VERSION`/`README.md`; and regenerates
  `site/`. Binding results live in private gate records and the `v3.2.0` tag message.
- **3.1.1** (PR #131, merge `75c496c`, tag `v3.1.1`, tree `c2a5c53`, CI `52432601976`, Pages
  `52434402051`): fixes `Q1` (`collectStepRuns` script deduplication),
  `Q2b`/`Q2c` ($O(1)$ Gradle dry-run epoch tracking and `GradleExclusionIndex`), and `C-1d` (plus
  sibling linear-time rewrites in `skills/mneves-ship-deploy/scripts/release-contract-check.py`);
  adds permanent `mvn --val verify` and CPU-time linear-scaling regression tests; folds `v3.1.0`
  into `docs/readiness/ledger.md`; re-verifies orchestrator Defaults on `2026-12-28`; adds required
  CI ruleset on `main`; and regenerates `site/`. Binding results live in private gate records and
  the `v3.1.1` tag message.
- **3.1.0** (PR #120, merge `574fb96`, tag `v3.1.0`, tree `bdacdaf`, CI `52330042406`, Pages
  `52332502305`): completes actionable `plans/009` backlog and audit
  hardening (`NV-2` base-commit `pr-evidence`, `H-1` `pstack` `bun audit` + Dependabot entries, `H-5`/
  `C-3` `O_NOFOLLOW` reads & writes + full ancestor symlink refusal, `H-6` 4 MiB `runCommand` cap, `H-7`/
  `C-2` invisible/bidi/tag stripping in `pr-wait`, `H-11`/`C-4` `srs_db.py` symlink refusal incl.
  `-journal` + `0700`/`0600` + `connect()` tightening, `H-12` `document.html` CSP incl. `base-uri`/
  `form-action`, `C-1`/`C-1b`/`C-1c`/`C-10` shared pre-read 1 MiB `readBoundedText` backing
  `readText`/`readJson`/`shared.ts`/`deps/*.ts` + `Bun.YAML.parse` root-mapping step-scoped
  `hasWorkflowCommand` (heredoc bodies incl. empty/unquoted-continued skipped, redir operands
  consumed, arithmetic `$((...))`/`((...))` preserved, real `\n` separators) + Cargo subcommand/
  libtest `--list`/`--help`/`-h`, Maven `-D`/`--define`, Gradle `--task`, shared `hasMakeTarget`
  (Rust/Java), and Rust `hasJustRecipe` guards + linear `parsePep508`/`extractAppName`), adds strict `--static-only`/
  `--no-exec`, honest Rust/Java parity, recursive Bazel detection, 35 dead-key removals, memoized
  static concurrency (6) + serial subprocess checks + `runCachedCommand`, `actions/cache@v5.1.0`
  (verified `cccc` archive via `--cache-dir`, non-symlink dir validated before hit/miss) + parallel `agentskills validate`, Biome `preset: "recommended"`
  + formatting, `marked 18.4.4`, `tools/scripts/check-all.sh` (read-only `site/` freshness,
  `deploy.test.sh`, `sync-pstack.test`, strict `agentskills`), root explicit-only `openai.yaml`
  metadata, and targeted `cccc > 5` / regex tests. Binding results live in private gate records
  and the `v3.1.0` tag message.
- **3.0.4** (PR #119, merge `9fa8182`, tag `v3.0.4`, tree `b634225`, CI `51819327178`, Pages
  `51821277805`): hardens the eval harness (`tools/scripts/eval_cli.py`), readiness TOML
  (`parseSafeToml` via `Bun.TOML.parse`)/workspace/TS-adapter checks, flaky Bun test deadlines
  (`Atomics.wait` daemon check), `council` `agy_member.py` credential staging and complexity
  (+ `skills/council/tests/test_agy_member.py`), `srs_db.py` WAL and connection lifecycle,
  `mneves-motion-film` empty/silent-audio guards, `.githooks/pre-commit` and `init.sh` hook wiring,
  batched `marked` link extraction in `check-catalog-hygiene.py`, `routing-eval` rev 20, and
  doc/review alignment (`HOWTO.md`, `PRODUCT.md`, `plans/`, `autoreview`, `mneves-fable-orchestrator`).
  Binding results live in private gate records and the `v3.0.4` tag message.
- **3.0.3** (PR #118, merge `00c78d2`, tag `v3.0.3`, tree `9348499`, CI `51813031695`, Pages
  `51815429796`): applies Dependabot updates `#109`–`#112` (`actions/upload-pages-artifact` `v5.0.1`,
  `@biomejs/biome` `^2.6.11`, `typescript` `^7.1.2`, `marked` `18.4.2`), refreshes `tools/bun.lock`,
  and rebuilds `site/`. Binding results live in private gate records and the `v3.0.3` tag message.
- **3.0.2** (PR #117, merge `9d19638`, tag `v3.0.2`, tree `58d0712`, CI `51593891451`, Pages
  `51597062904`): adds effective cost-per-task and reasoning-effort discipline to
  `mneves-fable-orchestrator`, aligns `HOWTO.md` and `docs/usage-efficiency.md`, updates
  `tools/routing-eval/cases.json` to revision 19 (`O20`, `O21`), folds `v2.9.1`–`v3.0.1` binding
  records into `docs/readiness/ledger.md`, and rebuilds `site/`. Binding results live in private
  gate records and the `v3.0.2` tag message.
- **3.0.1** (PR #116, merge `e08be92`, tag `v3.0.1`, tree `d4fa9d5`, CI `51177980328`, Pages
  `51181053836`): fixes `LOW-01` in `chaos-engineering` so partial test execution reports
  `incomplete` instead of `passed` (while preserving `found-bugs` precedence), with aligned report
  template, `HOWTO.md`, and rebuilt `site/` pages. Binding results live in private gate records
  and the `v3.0.1` tag message.
- **3.0.0** (PR #108, merge `8aae099`, tag `v3.0.0`, tree `c1c5f10`, CI `51169355254`, Pages
  `51173372872`): one skill per objective, `30 -> 26` root skills. Three YouTube format skills
  became references of `mneves-youtube-decision-system`, `imagegen-frontend-mobile` is archived
  and `council` no longer reviews changes. Binding results live in private gate records and the
  `v3.0.0` tag message.
- **2.9.2** (PR #114, merge `c374fb7`, tag `v2.9.2`, tree `95eb9b2`, CI `51158470052`, Pages
  `51161007497`): corrects readiness help, missing-tool diagnostics and the routing evaluation
  history.
- **2.9.1** (PR #115, merge `6add2db`, tag `v2.9.1`, tree `79ea78a`, CI `51155168470`, Pages
  `51157947263`): covers readiness report output, literal release paths and autoreview help.
  Binding results belong in private records and the release tag.
- **2.9.0** (PR #107, merge `492257e`, tree `dc9788c`, CI `51133518464`, Pages `51136584485`):
  Claude Opus 5.6 in every Opus seat, `technical-writing` without its
  controlled-language layer, and the fixes from a full release audit: `deploy.sh` accepts only the
  operator's own untracked gate records; the readiness checker, `watch-pr`, `ship-pr` and `statechart` no
  longer run code named by the folder around them; five programs print outside text as plain text. Bun
  1.5.0. Binding results live in private gate records and the `v2.9.0` tag message.
- **2.8.0** (2026-12-22): merged as `72bac8b` (PR #113, tagged `v2.8.0`, tree `e0a01bd`; CI
  `51088286530`, Pages `51091928131`), adding standalone `chaos-engineering` (adapted from `samsantosb/ship-it`
  `546a9459`, MIT; root catalog `29 -> 30`), `## Domain criticality` in
  `mneves-agent-readiness/references/context-file-template.md`, 5-keyword bounded redundancy scan
  in `mneves-mode/references/playbook-decide.md`, optional `chaos-engineering` hook in
  `playbook-build.md`, updated catalog/routing/ledger/HOWTO/NOTICE/install-profiles and
  regenerated `site/`. Defaults re-verified on `2026-12-22` with no model id change.
- **2.7.0** (2026-12-19): merged as `9412034` (PR #106, tagged `v2.7.0`, tree `28ab4c4`; CI
  `50553668013`, Pages `50554777407`), adding repository governance templates and risk policy
  (`.github/CODEOWNERS`, `.github/ISSUE_TEMPLATE/decision-locked-ticket.md`,
  `.github/pull_request_template.md`, `.github/pr-risk-policy.json`), standalone PR
  evidence/verification-integrity guard and CI job (`tools/scripts/check-pr-evidence.py`,
  `pr-evidence`), portable JIT path-triggered `PreToolUse` skill hook
  (`tools/scripts/skill-route-hook.py`, `.claude/skill-triggers.json`), workflow hardening across
  `full-stop`, `babysit-pr`, `mneves-verify`, `mneves-agent-readiness`, `t3-dispatch.md`, and
  `mneves-mode` playbooks, and governance docs in `CONTRIBUTING.md`, `docs/skill-routing.md`, and
  `AGENTS.md`. Defaults re-verified on `2026-12-19` with no model id change.
- **2.6.0** (2026-12-16): merged as `1b8e9a4` (PR #99, tagged `v2.6.0`, tree `317df77`; CI
  `49941871177`, Pages `49944929613`), adding T3 Code dispatch (`references/t3-dispatch.md`),
  read-only workspace usage measurement (`tools/scripts/t3-usage.py`), GPT-6.3 Astra / Opus 5.5
  (`high`) / DeepSeek-V4.1-Flash-1214 routing defaults (`collections/pstack` + `autoreview`),
  owner-restricted manual GitHub Pages publications, and `council` `agy_member.py` monotonic timeout
  and process-group cleanup. See [routing evidence](docs/specs/routing-eval/progress.md).
- **2.5.0** (2026-12-16): merged as `0803952` (PR #105, tagged `v2.5.0`, tree `4aa4d96`), adding `mneves-bot-mncode-bridge` (carries the originating mncode thread id on OpenBot notices so user-approved OpenBot replies return to the same thread with `mncode thread send`, including `/btw` side-chat handling for busy threads), taking the root catalog from `28 -> 29`, updating README/HOWTO/AGENTS/ledger/routing docs, and regenerating the GitHub Pages catalog and guide.
- **2.4.0** (2026-12-16): merged as `a6356e5` (PR #104, tagged `v2.4.0`, tree `b8793e6`; CI `49814681251`, Pages `49818180475`), adding five portable OpenBot-originated skills (`mneves-youtube-decision-system`, `mneves-openbot-routine-pre-wake-checks`, `mneves-explainer-documentary`, `mneves-shorts-2d-in-3d`, `mneves-shorts-mechanism-inside`, root catalog `23 -> 28`), `council` Antigravity Gemini member (PR #101 + ADC/SIGTERM hardening), `mneves-fable-orchestrator` macOS Codex Seatbelt Chrome SIGABRT rule (PR #103), regenerated site/guides, and folded `2.3.4` binding into the ledger (cursor `6b724d1`).
- **2.3.4** (2026-12-11 UTC closeout): merged as `6b724d1` (PR #98, audit `38dd248`, identical tree `98ae4c6`, tagged `v2.3.4`); CI run `48694406067` and Pages run `48696256382` green, served files byte-verified. Hardens `mneves-security` (`references/audit.md`, `references/attack-classes.md`, `references/launch-controls.md`) for PostgreSQL RLS role-chain isolation and folds the `2.3.3` binding into the ledger (`e92170d`). Ledger bookkeeping is folded into `2.4.0` (cursor `6b724d1`).
- **2.3.3** (2026-12-10 UTC closeout): merged as `e92170d` (PR #96, audit `34ae703`, identical tree `967930d`, tagged `v2.3.3`); CI run `48606645066` and Pages run `48609947617` green, served files byte-verified. Encoded `autoreview`'s Codex `projects` trust override as an inline TOML table for `codex-cli 0.175.0` dotted-path compatibility and folded the `2.3.2` binding (`519711c`) into the ledger. Ledger bookkeeping is folded into `2.3.4` (cursor `e92170d`).
- **2.3.2** (2026-12-10 UTC closeout): merged as `519711c` (PR #95, audit `a4c30ff`, identical tree `f16da9a`, tagged `v2.3.2`); CI run `48497306648` and Pages run `48498956890` green, 7 served files byte-verified. Dropped the closed tstack record from `AGENTS.md` Run notes, aligned the README badge with `VERSION`, re-verified Defaults ids on 2026-12-10, and folded the `2.3.0` binding (`5c30406`) into the ledger; `2.3.1` (`831f565`) shipped without a local binding record and was covered by the `2.3.2` delta audit. Ledger bookkeeping is folded into `2.3.3` (cursor `519711c`).
- **2.0.0 candidate**: semver-major catalog consolidation, explicit `/mneves-mode` workflow router,
  DeepSeek disablement, heavy-skill slimming, Hardening Protocol V3 integration, and
  `collections/pstack` upstream refresh (`pstack 0.15.46` + `/reframe` from `0.15.48`,
  `pstack-claude 0.9.153`, 43 skills). Retires negative-lift root skills (`mneves-superaudit`,
  `mneves-socratic-tutor`, `mneves-eli5`) and adds explicit-only `mneves-mode` (`25 → 23` root
  skills), slims `mneves-security`, `mneves-ship-deploy`, `council`, `untangle-codebase`, and
  `babysit-pr` behind one-level-deep `references/`, disables DeepSeek across root skills and
  `collections/pstack` (removing the economy fallback row and `dsh-tools.md`), adds CI
  catalog-hygiene guard (`check-catalog-hygiene.py`), confusion-matrix eval (`catalog-eval.py`),
  zero-skill baseline-delta eval (`baseline-delta-eval.py`), and curated install profiles
  (`install-skills.py`), and updates routing-eval to revision 13 (36 cases, 96 anchors). Binding
  results live in the private exact-candidate gate records and the `v2.0.0` tag message.
- **1.52.2** (2026-11-21 UTC closeout): merged as `852261b` (PR #72, tagged `v1.52.2`); the landing
  page's changelog rows wrap long words so the page no longer scrolls sideways at 390px, and folds
  in the 1.52.1 ledger bookkeeping and spec results.
- **1.52.1** (2026-11-21 UTC closeout): the orchestrator's economy executor moves to GLM-5.3 on
  pi and a new economy fallback row keeps DeepSeek v4.1 Flash as the last resort (owner,
  2026-11-20 and 2026-11-21); the OpenCode Go allowance is shared, so a spent allowance blocks
  both. Routing-eval revision 12 (`O13` changed, new `O19`). Merged as `f91d7cb` (PR #71, audit
  `995f940`, identical tree `5871977`), tagged `v1.52.1` after CI run 44863927813 and Pages run
  44865530911 succeeded and served files matched byte for byte. Security WAIVED six standing
  controls; readiness ready with 26 waivers; independent acceptance passed (one Low). The ledger
  bookkeeping is folded into 1.52.2 (cursor `f91d7cb`).
- **1.52.0** (2026-11-19 UTC closeout): adds native `--engine agy` to `autoreview`
  (Antigravity CLI `>= 1.5.12`,
  `gemini-4-neon-xhigh`, stdin NDJSON `stream-json`, isolated `HOME` staging auth only to block
  global/plugin hooks, explicit `modelProvider: "gemini"` opt-in for `GEMINI_API_KEY`,
  `--disable-slash-commands`, `--sandbox`, session-only `--settings` enforcing Default mode
  `agentMode: ""`, `toolPermission: "strict"`, deny-all rules, `allowNonWorkspaceAccess: false`,
  `enableTerminalSandbox: true`, `--json-schema`, stream permission/tool verification, narrowed env
  allowlist preserving `AGY_ADC_AUTH` and ADC region/project env while refusing
  `GOOGLE_GEMINI_BASE_URL`, word-boundary `--help` flag probes), configures `gemini-4-neon-xhigh`
  as the coding fallback (unattended `agy-yolo` strictly inside an enclosing container/VM sandbox
  when explicitly authorized; blocked otherwise) and first read-only review fallback (`autoreview
  --engine agy`, falling through to the second fallback when `autoreview` is not installed) after
  `gpt-6.2-sol` in `mneves-fable-orchestrator` and pstack adaptation 11 (skipping client,
  personal, regulated, or unapproved-provider repos), moves routine Codex seats to `medium`
  reasoning, and updates `tools/routing-eval/cases.json` (`O8`, `O14`, plus `O16`, `O17`, `O18`).
  Merged as `633a2b3` (PR #70, audit `99fd898`, identical tree `58d2bdd`), tagged `v1.52.0`
  after CI run 44633046725 and Pages run 44637661958 succeeded and served files matched byte for
  byte. Security WAIVED six standing controls; readiness ready with 26 waivers (the 16
  candidate-only ones to 2026-11-28T23:59:59Z); independent acceptance passed (diff-only, seven
  Low). The 1.51.5 and 1.52.0 ledger bookkeeping is folded into the next release (cursor `633a2b3`).
- **1.51.5** (2026-11-18 UTC closeout; 1.51.4 folded in, never released): Sol and Astra routes
  moved to `gpt-6.2-sol` and `gpt-6.2-astra` at reasoning high (Pi rows stayed on 6.1);
  ROOT-B-H01 fixed (SRS output neutralizes terminal control bytes; `export --output FILE` writes
  an owner-only `0600` file); delegation briefs tell workers not to call an advisor tool and to
  use bounded reads. Merged as `db40ae4` (PR #67, audit `bb61f2f`, identical tree `23bc86f`),
  tagged `v1.51.5` after CI run 44246566334 and Pages run 44249875672 succeeded and served files
  matched byte for byte. Security WAIVED six standing controls; readiness ready with 26 waivers
  (the 16 candidate-only ones renewed to 2026-11-28T23:59:59Z); independent acceptance passed on
  the seventh attempt.
- **1.51.3** (2026-11-14 UTC closeout): the Opus 5.5 prompt-audit edits: pstack adaptation 09 (the
  `general-purpose` fallback for `pstack:*` agent types, setup-pstack's rules claim, boosters and
  fixed caps) and the orchestrator and teach-back-srs cleanups. Merged as `9d90d4a` (PR #61, audit
  `8ff1b75`, identical tree `921e828`), tagged `v1.51.3` after CI run 43615807076 and Pages run
  43617123788 succeeded and the served files matched. Security WAIVED six standing controls;
  readiness ready with 26 waivers; independent acceptance passed on the third attempt.
- **1.51.2** (2026-11-14 UTC closeout): `pr-wait` counts a required check bound to a GitHub App
  only from that app (ROOT-H02), and the site's HTML guard rejects markup left unfinished at the
  end of `HOWTO.md` (TOOLS-H01); both were confirmed Low by the 1.51.1 gate. Routing-eval
  revision 10. Merged as `704904c` (PR #60, audit `6c83b0f`, identical tree `b6db05c`), tagged
  `v1.51.2` after CI run 43549628577 and Pages run 43550845859 succeeded and the served files
  matched. Security WAIVED six standing controls; readiness ready with 26 waivers; independent
  acceptance passed.
- **1.51.1** (2026-11-14 UTC closeout): when no Codex account can run, the orchestrator's reviewer
  seat falls back to Fable at reasoning high instead of blocking the gate. Routing-eval revision 9
  (O14). Merged as `e0b3776` (PR #57, audit `577bff4`, identical tree `3cbed26`), tagged `v1.51.1`
  after CI run 43531981851 and Pages run 43534216988 succeeded and the served files matched.
  Security WAIVED six standing controls; readiness ready with 26 waivers; acceptance passed on the
  first attempt. ROOT-H02 and TOOLS-H01 stayed open as Low by the owner's choice.
- **1.51.0** (2026-11-13 UTC closeout): skill text aligned with Anthropic's "Prompting Claude Fable
  5.2" guide and OpenAI's GPT-6 prompting guide. The Claude main session is Opus at reasoning
  medium (Fable keeps the planner and plan-advisor seats); implementation is dispatched only when
  substantial, independent and checkable; approval boundaries name what they cover; review gates
  in untangle-codebase, mneves-security, ship-deploy and motion-film are scoped to the work that
  needs them; user instructions take precedence over skill procedure. Routing-eval revision 8 (O1).
  The gate confirmed autoreview Git collection findings (RSCR-H01 to H04, H06; H03 High: a
  checkout-configured signature program ran) and the owner chose fix over waiver: signature
  display off, `.gitmodules` ignore overridden, gitlinks printed as one line, sensitive-path
  omissions reported, and local/auto review refuses a populated submodule. Merged as `2ecd2d0`
  (PR #56, audit `7e1b7d4`, identical tree `957981a7`), tagged `v1.51.0` after CI run 43486742852
  and Pages run 43489247922 succeeded and the served files matched. Security WAIVED six standing
  controls; readiness ready with 26 waivers. Acceptance passed on the third attempt (an advisory
  endpoint that needs POST, then missing Python advisory evidence).
- **1.50.0** (2026-11-11 UTC closeout): the rest of the read-only audit. The readiness assessor's pillar levels
  follow each pillar's score, checks with no implementation for a language are skipped instead of
  failing, an unsupported `--language` exits 2, and its file cache and duplicate helpers are gone.
  The reference `release.sh` reads the security record with `json_fields` (one JSON object, no
  repeated top-level key) in place of a line regex, and CI runs
  the Python floor-compile tests instead of skipping them. It folds the 1.49.0 binding run into
  the readiness ledger and plan (cursor `afcf6de`). Left open on purpose: autoreview's defensive
  `getattr` reads (L-09), `deploy.sh` process count (L-10), CI syntax lists (L-11), `bun-types`
  (Q-06), specs kept as history (D-24, D-25), and the unconfirmed hypotheses ROOT-H02 and ROOT-H03.
  Merged as `0c1b638` (PR #55, audit `59d08af`, identical tree `b52f607d`), tagged `v1.50.0`
  after CI run 43092519321 and Pages run 43095093871 succeeded and the served files matched the gated tree. Security WAIVED six standing controls;
  readiness ready with 26 waivers, sixteen of them candidate-only conditional approvals to
  2026-11-14T23:59:59Z. A first independent acceptance failed on one Low evidence finding (IA-03);
  the second passed.
- **1.49.0** (2026-11-11 UTC closeout): the orchestrator's main session became the planning seat
  (it plans, advises and reviews; executors build from a written spec; the local fallback row is
  the economy executor with a data-disclosure limit; a non-trivial plan is red-teamed first), with
  routing-eval revisions 6 and 7. The "certain" findings of a read-only audit were fixed,
  including a readiness-assessor bug where a mistyped option disabled a CI gate. The site's
  catalog dropped the stale "new" highlight, the guide page took the landing page's header and
  type, and pstack adaptation 08 says Codex's substitute models are not Opus. Published as
  `afcf6de` (PR #54, audit `d8038a8`, identical tree `535ba63c`), tagged `v1.49.0`; CI run
  43017650551 and Pages run 43019616907 succeeded and the served files matched the gated tree.
  Security WAIVED six standing controls; readiness ready with 26 waivers, sixteen of them
  candidate-only conditional approvals to 2026-11-12T23:59:59Z. Two earlier candidates stopped:
  one on two Low acceptance findings, one on the eval's baseline control; both were fixed.
- **1.48.0** (2026-11-11 UTC closeout): closed the two needs-validation items the 1.47.0 gate
  carried. Autoreview refuses the Kimi engine without `--allow-kimi-argv-prompt`, because Kimi
  Code takes the prompt only as a process argument other local accounts can read (RS-H01).
  `pr-wait` knows review and deploy bots by their own GitHub App, not a name fragment (ROOT-H01).
  The routing eval moved from private scratch into `tools/routing-eval/` with a deterministic CI
  freshness check; live runs stay a release step, each sample asked once with the Codex consumer's
  shell tool disabled. Published as `93bf9f9` (PR #53, audit `dc65309`, identical tree
  `f97af5d1`), tagged `v1.48.0`; CI run 42956613883 and Pages run 42957770657 succeeded and the
  served files matched the gated tree. Security WAIVED six standing controls; readiness ready with
  26 waivers, sixteen of them candidate-only conditional approvals to 2026-11-12T23:59:59Z. An
  earlier candidate (`b7f0f44`) failed independent acceptance on a finding in the new eval runner;
  the fix removed its retry loop.
- **1.47.0** (2026-11-10 UTC closeout): adds `mneves-socratic-tutor`, adapted from
  janestreet/agent_skills `socratic-tutor` at `7c6715c` (MIT) under the owner's chosen prefix,
  with next-turn trials written first (`docs/specs/mneves-socratic-tutor/`). It moved the Fable
  seats to `claude-fable-5-2` and, by owner rule, runs every Opus selection at medium reasoning:
  the orchestrator's Opus seats, autoreview's Claude engine on an Opus model, and pstack's `opus`
  roles (adaptation 07). Published as `ae1e809` (PR #48, audit `366bd67`, identical tree
  `be7ca9bf`), tagged `v1.47.0`; CI run 42778058783 and Pages run 42780310301 succeeded and the
  served files matched the gated tree. Security WAIVED six standing controls; readiness ready
  with 26 waivers, sixteen of them candidate-only conditional approvals to
  2026-11-10T23:59:59Z; independent acceptance passed on a different model after a routing eval
  with expected outcomes was added (two earlier acceptance rounds failed without one).
- **1.46.1 provenance correction**: `deploy.sh` preserves the original audit origin through
  repeated MERGED/tag resumes and further identical-tree transfers; same-commit fresh records
  keep empty security and absent readiness provenance fields. The real-CLI/local-Git/fake-provider
  suite passes 75 cases; the original script fails five provenance cases while its 69 existing
  cases pass. Published as `b6630d8` (PR #47, audit `44464be`, identical tree `a534fcdb`), tagged
  `v1.46.1`; CI run 42157377755 and Pages run 42159253816 succeeded and the served files matched
  the gated tree. Security WAIVED six standing controls; readiness ready with 26 waivers, sixteen
  of them candidate-only conditional approvals that expired 2026-11-06T23:59:59Z; independent
  acceptance passed under that release's owner-approved reviewer exception.
- **1.46.0** (2026-11-05 local / 2026-11-06 UTC closeout): published as
  `0f3047be818069bcc1f2d91150f0e394505b55e3`, tagged `v1.46.0`; original full audit
  `24f387652c70c3507af5fc310d3eae5cd9c49896`, identical tree
  `23c0cf57ce4886512b72b792526ba98878923b8a`. The canonical production readiness record
  was written 2026-11-06T00:48:02Z, valid until 2026-11-06T23:59:59Z: ready, zero open
  blockers, independent acceptance pass. Final full-unit dispositions are 20 PASS,
  66 NOT APPLICABLE, 26 WAIVED, 4 advisory FAIL and 20 advisory NOT TESTED; the unit includes
  distributed SQLite/AI tools and conservatively treats unresolved stake as blocker scope.
  Ten existing waivers expire 2027-01-25T23:59:59Z. AI-02 has that same expiry but was
  approved only for 1.46.0; fifteen further candidate-only waivers expire
  2026-11-06T23:59:59Z. Those sixteen exceptions are not renewed by the 1.46.1 bookkeeping.
  Final evidence is `.scratch/readiness/24f387652c70c3507af5fc310d3eae5cd9c49896/binding-assessment.json`
  and `.scratch/readiness/0f3047be818069bcc1f2d91150f0e394505b55e3/production.json`, alongside the
  corresponding private security records and the annotated tag. The earlier baseline draft
  is not the final binding verdict. Restricted reports stay private; the ledger preserves
  exact IDs, effective tiers, underlying gaps, owners, expiries and approval-scope pointers.
- **1.45.0** (2026-11-04): PR #40 (pstack 0.15.36 sync, `docs/skill-ledger.md`, bounded
  workflows) and PR #39 (Biome 2.6.4) in one gated tree; PR #38 closed as superseded by #40; the
  1.44.0 and PR #37 binding runs folded into the ledger (cursor `c3dc2bb`); the documentation and
  hardening items those gates left (E-1/D-B9, D-B6, D-B8, D-B1r/D-B2r, D-B10 to D-B14, D-M1;
  pr-wait L-9/H-A7, motion-film H-M2 to H-M6) done; `tools/scripts/init.sh` and `deploy.sh` (the
  release procedure as a tested script) added; `plans/004` names the ledger-writing closeout
  script as the next step. Needs-validation items C-A6, C-A2, L-6, B-03 and AI-1 still wait for the owner's
  authorization of a disposable public repository or live provider calls.
- **1.45.1** (2026-11-04): the nine commits PR #40 gained after 1.45.0 branched from it
  (15e0298..c46c77c4: the tstack review record, `plans/005`, the `pr-wait` incomplete-read fixes,
  the landing-page contrast fix and `check-site-copy.sh`); the 1.45.0 binding run folded into the
  ledger; `deploy.sh` refuses a readiness record without `independent_acceptance` and prints each
  waiver id once; `changelog-rows.py` keeps a wrapped bullet's whole sentence. Merged as `a53b03cf`
  (PR #42); main CI run 41828329349 (attempt 2) and Pages run 41830567961 succeeded at 12:35Z and
  `v1.45.1` was tagged at 12:36Z; the tag was written by hand after the first CI attempt's
  cancellation stopped `deploy.sh`.
- **1.45.2** (2026-11-04): the Pages CI waiver (`static.yml`, `check-pages.test.py`, CONTRIBUTING's
  manual release sequence), built by another session on 1.45.1 and pushed to `main` with
  `[skip ci]` as `7587b764`; published by the owner's waiver dispatch (Pages run 41832914376,
  12:51Z) and tagged `v1.45.2`. Its changelog paragraph that 1.45.1 was unpublished was true when
  written (12:25Z) and superseded by 12:36Z.
- **1.45.3** (2026-11-04): the readiness record contract gains the keys the release script reads
  (`tree`, `independent_acceptance`, `evidence`, `reused_from`), `deploy.sh` enforces each record's
  contract (required, unknown and repeated keys), computes the Readiness line in Python (no glob)
  and resumes a MERGED pull request at the CI wait; the 1.45.1 and 1.45.2 binding runs folded into
  the ledger (cursor `7587b764` at that checkpoint). Published as `f0abfa0`, tagged
  `v1.45.3`; Pages run `41911195014`, seven served files and nine live browser criteria
  passed. Security WAIVED six existing controls, readiness ready with ten existing waivers;
  fresh acceptance passed under that release's owner-approved routing exception. Its binding
  run is folded into the ledger by the 1.46.0 candidate; later binding results stay in the
  private gate records and annotated release tag.
- **1.44.0** (2026-10-30): pr-wait fails closed on malformed or untyped check entries and
  reports a failure seen on the tenth incomplete read; babysit-pr docs complete the exit list;
  the orchestrator's reviewer seat moves to the builder-class models, crossed (owner rule
  2026-10-30: planning models only plan and advise); 1.43.0's ledger bookkeeping folded in.
- **1.43.0** (released and live 2026-10-29: PR #30 merged as `f7f3958`, which also closed #29;
  tag `v1.43.0`): five PR workflow skills adapted from tstack (`full-stop`, `takeover`,
  `modernize`, `babysit-pr` with `pr-wait`, `leaving-pr-comments`), council review mode with pi
  in place of Cursor, proof as evidence observed in the session, and staging turned off after
  production (`cf.env-triggers` FAIL, readiness CST-03). Six gate candidates (five drafts superseded
  before binding, then `3937725`); each confirmed
  Medium was fixed first at the owner's choice. The last, `3937725` (tree `63881a5`, equal to
  the merge's), is WAIVED with no confirmed finding and independent acceptance PASS; readiness is
  `ready` with 0 open blockers. Ten owner waivers run to 2027-01-25T23:59:59Z (SEC-15, SEC-17,
  SEC-20, SEC-21, SEC-23, CMP-06, DEL-04, DEL-09, ASY-02, OPS-04). Main CI, Pages and all seven
  served files matched the gated tree before the tag.
- **1.42.0** (2026-10-28, PR #29): ledger consistency guard, release closeout procedure
  (`docs/specs/release-closeout/spec.md`), honest readiness-check docs (RC-A-01, Medium,
  pre-existing), skill-text hardenings and the Dependabot `bun` fix. The final gate round also
  fixed `codex-lane` running a workspace `json.py` outside the sandbox (now `python3 -I`), the
  same pattern in the reference release scripts, quadratic regexes, `bunx` downloads, and SRS CSV
  formula cells; the owner asked to fix every finding, not defer them. The owner chose a
  fresh full security audit before merge, and waivers for the nine open controls to
  2027-01-25T23:59:59Z. It shipped inside 1.43.0 and was never tagged on its own.
- **1.41.0** (2026-10-26, released and live): includes the unmerged 1.39.0 work,
  guideline corrections, readiness source checks and dead-code removal, hash-locked CI
  dependencies, the reference Agent Skills validator and CI-bound Pages publication.
  PR #28 merged on 2026-10-27 as `cc7285e`, whose tree equals the audited candidate `781922a`;
  main CI passed all four jobs, Pages published it, and all eight served URLs match the
  tracked bytes. The security gate is WAIVED (SEC-17, SEC-20, SEC-21, SEC-23, CMP-06) and
  readiness is `ready` under nine owner waivers (those five plus DEL-04, DEL-09, ASY-02,
  OPS-04) for this single release, expiring 2026-10-28T03:37:58Z; the controls stay open in
  `docs/readiness/plan.md`. On 2026-10-27 it had no tag yet (owner approval pending), so the
  documented rollback pointed at `v1.40.0`; the binding result belongs in that tag's message.
- **1.40.0** (2026-10-23; PR #27 merged as `b62072e` on 2026-10-24, published to Pages and
  tagged `v1.40.0`): adds the attributed `council` and
  `security-audit` packages, bringing the default catalog to seventeen skills. Council keeps
  exact-round independent deliberation but enables only capability-checked Claude/Codex/Cursor
  adapters and records unsupported members; Cloudflare's six-phase audit preserves its complete
  validators and tests. `mneves-security` retains remediation/privacy/deploy ownership and routes
  only explicit Cloudflare-style deep audits to the new sibling. The orchestrator routes explicit
  council requests and gains one local fallback lane that may be used only when no Claude or
  Codex seat can run. PR #26's 1.39.0 work never reached `main` on its own and shipped inside
  1.41.0. This file does not record the 1.40.0 gate or independent-verification results.
- **1.38.0** (2026-10-18, released and live): still fifteen default skills. The SLO and
  incident-learning procedures ship as guides in `docs/sre-guides/` plus eight prompts in
  `docs/sre-prompts.md`; the candidate skills `mneves-slo` and `mneves-incident-learning` were
  retired. Under `docs/specs/sre-workflows/spec.md`, a skill stays if it shows better
  behaviour than a competent prompt with no new wrong behaviour, or equal behaviour plus
  observed automatic discovery; with neither, its entrypoint is retired. Round 1 (first package contents, one bundled response per
  arm, source-blind scoring): baseline 8 met / 11 partial, candidate 13 met / 6 partial, one
  regression (an active-incident exception). Unnamed requests loaded the skills on Claude Code
  and Codex; standalone dashboard reads loaded neither. Round 2 failed SOURCE and BEHAVIOR;
  round 3, the one behavioural run against the corrected sources, scored baseline 14 met /
  5 partial and candidate 15 met / 4 partial (gains E2, E3, E13; regressions E9, E18, which
  stated absences as fact), so BEHAVIOR was FAIL. Round 4, after a source correction and a
  harness repair, scored 18 semantic cases: baseline 12 met / 6 partial, candidate 14 / 4;
  discovery and all eight non-trigger controls passed, but E2 and E10 added new unsupported
  claims and further answers asserted reliance, cause or measurement, so both skills failed
  retention and were retired. UI passed on a local preview whose seven site hashes equal the
  shipped bytes. Merged as `1f93ab1`, deployed to GitHub Pages with served bytes matching the
  gated tree, tagged `v1.38.0` and released; CI green before and after the merge. The security
  gate for `b95604c` is WAIVED (SEC-13, SEC-17, SEC-20, SEC-23, CMP-06) and readiness is `ready`
  under eleven owner waivers expiring 2026-10-25T23:59:59Z, recorded in
  `docs/readiness/ledger.md` and `.scratch/readiness/production.json`.
- **1.37.0** (2026-10-16): fifteen default skills, adding `mneves-production-readiness`, a deploy
  gate for data, recovery, money, operations, UX and maintainability (104 controls plus 32
  security and compliance rows imported from the `mneves-security` gate record). Release
  contract version 2 adds the readiness record (guarantee 11). Owner decisions: delta cadence,
  staging blocks on DM-02/DM-03/TST-05 only, production waives blocker and contract rows by
  name, readiness also runs on the dev stop.
- **1.36.0** (2026-10-16): closes the 1.35.0 gate waivers. F-01 (TOML prototype pollution)
  and F-02 (timeouts that left commands running) are fixed test-first and `tools/` gains
  `bun test` in CI; pages and the readiness report carry a meta CSP and load no third-party
  fonts; `SECURITY.md` documents access, a compromise runbook and data handling.
- **1.35.0** (2026-10-15): `mneves-security` gains a mandatory deploy gate (full audit of the
  exact candidate, PASS/BLOCK/WAIVED verdict record) and 32 launch controls whose IDs match
  the production-readiness catalog; `mneves-ship-deploy` and `mneves-verify` route to it.
  `mneves-ship-deploy` gains a dev stop (dev -> staging -> prod, `-alpha<N>` tags).
  Owner decisions: Critical/High blocks both targets, production waives every open launch
  control by name, full audit per new commit, gated rollbacks exempt, hotfix by waiver.
- **1.34.0** (2026-10-13): fourteen default skills, adding `mneves-security` with
  evidence-backed audit, authorized remediation and independent acceptance. The redesigned
  static catalog groups procedures by job, self-hosts typography and reports clipboard
  failures truthfully. The separate pstack collection has 36 skills; generation tests
  compare the catalog with source inventories and check guide landmarks/keyboard focus.
  Release and public verification evidence is tracked in PRs #13, #14 and #15.
- **1.31.0** (2026-10-04): pstack `tdd` is test-first by default (fourth local commit in the
  pstack-claude fork; `LOCAL-OVERRIDES.md` §6 there), and links to the fork's retired
  sections were repaired. The fork guards both with `tests/local-overrides.test.mjs`.
- **1.30.0** (2026-10-04): `collections/pstack` vendors 32 pstack skills from a local
  pstack-claude fork (`UPSTREAM` pins it; `tools/scripts/sync-pstack.sh` regenerates it). The
  default install still covers `skills/` only. pstack's `tdd` and `teach` keep their names by
  the owner's choice, colliding with Matt Pocock's.
- **1.29.0** (2026-10-02): twelve skills. `mneves-chatgpt-search` adds a portable
  official-guidance workflow for discovery, crawler access, citations and referral
  attribution, with training preferences and privacy preserved. Catalogs and HOWTO
  document the read-only, local-improvement and measurement modes. No ranking promise
  or new analytics dependency; repeated ChatGPT answers remain separate from API results.

- **1.27.0** (2026-09-30): ten skill entrypoints use conditional detail and bounded work.
  Portable Codex routing separates ordinary Sol/medium, bounded Luna/medium, difficult Sol/high,
  routine Sol/high review and explicit Astra/xhigh specialists. Autoreview's access-only retry
  is Astra/high; caller overrides and security controls survive. Fresh-shell SRS commands use
  the discovered absolute helper path. Documentation byte reductions are not measured usage savings.

- **1.26.0** (2026-09-29): every Codex `gpt-6-sol` seat is `gpt-6.1-sol` `high` (orchestrator main
  session, heavy executor, reviewer fallback, autoreview access-only retry, `amp` default).
  Review and plan-advisor seats stay `gpt-6-astra` `xhigh`. Host aligned: `~/.zshrc` `codex-advise`,
  `codex-auto` `exec_model` default (and `codex-auto-test`), `default_subagent_model` in
  `~/.codex/config.toml`, and the 20 `~/.codex/agents/*.toml` roles (id only; all already `high`).
  Not aligned: the `[notice.model_migrations]` record, which is Codex's own acknowledgment log.
  The Claude main-session and heavy-executor seats also move from `xhigh` to `high` (a trial;
  frontend stays on Opus in the skill defaults). Host aligned: `~/.claude/settings.json`
  `modelSettings`, agent-runtime.md and its routing probe.
- **1.25.0** (2026-09-28): the Claude main session and ordinary Claude subagents run Sonnet
  (`claude-sonnet-5-5`) at `xhigh`, with an Opus advisor; frontend stays on Opus. Codex seats
  are unchanged. Host aligned: `~/.claude/settings.json` (model, modelSettings, advisorModel,
  allowlist, subagent env), `frontend-engineer` agent, `impeccable-*` agents pinned to Opus,
  agent-runtime.md. The advisor stays inactive while `DISABLE_TELEMETRY`/`DO_NOT_TRACK` are set.
- **1.24.1** (2026-09-25): every review seat runs `gpt-6-astra` `xhigh` (autoreview Codex default,
  orchestrator reviewer and plan advisor); the `gpt-6-sol` `xhigh` retry is unchanged. Host aligned:
  `~/.zshrc` `AUTOREVIEW_CODEX_THINKING`, codex-auto review default, six Astra agent TOMLs.
- **1.24.0** (2026-09-25): review runs on `gpt-6-astra` `high`, with an access-only retry on `gpt-6-sol`
  `xhigh` (autoreview Codex default and orchestrator reviewer seat). Host aligned: codex-auto
  review default, reviewer/verifier/critic agent TOMLs, agent-runtime.md.
- **1.23.3** (2026-09-23): README "Check the install" loop. Host fix: `mneves-verify`,
  `mneves-handoff` and `mneves-agent-readiness` had never been linked on this Mac; now linked in
  `~/.agents/skills` and all 13 agent skill dirs. A new skill needs this step on every agent.
- **1.23.2** (2026-09-22): Codex orchestrator seat `gpt-6-sol` `medium` (the Codex default, per the
  user); executor and reviewer stay `high`.
- **1.23.1** (2026-09-22): `handoff` renamed `mneves-handoff` (clash with mattpocock/skills
  `handoff`); AGENTS.md allows the prefix for a colliding adapted name. Autoreview test fixes that
  made CI green (`4b5c183`); `v1.23.0` was moved from `9dcc074` (CI red, test-only) to `4b5c183`.
- **1.23.0** (2026-09-22): reviewed OpenClaw agent-skills 0.1.0. Added `handoff` (MIT adaptation);
  autoreview imports upstream through `711711b8` minus the TruffleHog removal (#240, #244) and
  the Astra usage guidance; `mneves-verify` gains source-blind behavior checks and fake-work
  probes. Skipped: readme-standard, crabbox, beam, session-viewer, agent-transcript (tied to
  OpenClaw repos or services).
- **1.22.0** (2026-09-22): Codex execution, orchestration and review on `gpt-6-sol` `high`;
  `gpt-6-astra` `high` only as plan advisor for the Claude (Opus) main session. autoreview Codex
  default `gpt-6-sol`, access-only retry `gpt-6-luna` `xhigh`. Probes: `gpt-6-sol` answered at `high`
  and `xhigh`, `gpt-6-luna` at `xhigh`; a fake id is rejected (400). Host aligned (codex config, agent TOMLs, codex-auto, zshrc,
  agent-runtime.md, delegate-wave).
- **1.21.0** (2026-09-22, tag `v1.21.0`): Claude main seat moves from Fable to Opus (`opus`, which
  resolves to `claude-opus-5-5` on Claude Code 2.1.280); autoreview's `claude` engine defaults to
  `claude-opus-5-5`. The skill keeps the name `mneves-fable-orchestrator` so installs and references
  keep working. Host `agent-runtime.md` row updated; `~/.agents/skills/autoreview` (a copy, not a
  link, shared by the Claude and Codex skill links) re-synced from this repo.
- **1.20.0** (2026-09-22): `codex-lane fork` (A/B from one executor state) and the CI guard that
  keeps model ids inside the orchestrator's Defaults block with a verified-on date. Host config
  (`~/bin/codex-auto`, `~/.codex/agents` review roles, `agent-runtime.md`) aligned to Astra
  high for advice/review. Tags `v1.19.0` and `v1.20.0` pushed; `v1.10.0`–`v1.18.1` were never
  tagged on the remote although the changelog links them.
- **1.19.0** (2026-09-22): review against 2026 guidance. Claude seats in the orchestrator Defaults
  read "latest release" (`fable`, `opus` aliases) because "Opus 5.1" never existed; Codex seats
  keep 1.18.1 routing (Sol xhigh executes, Astra high orchestrates/advises/reviews). Frontmatter
  is spec-only (`skills-ref` rejects unknown keys) and executable skills carry `compatibility`.
  `codex-lane next` reports a refused resume; `codex-lane.test` runs against a fake `codex` in CI.
  Codex reads skills from `.agents/skills`, not `~/.codex/skills`.
- **1.18.1** (2026-09-12): Astra back to `high` for orchestration, advice and review (autoreview default high); Sol `xhigh` executes; a Codex session's model decides whether it orchestrates or executes.
- **1.18.0** (2026-09-12): orchestrator routes main = Fable 5.1 | Astra xhigh, frontend = Opus 5.1, heavy executor = Sol xhigh, reviewer = Astra xhigh; autoreview Codex default rises to Astra xhigh.
- **1.15.0 beta candidate** (2026-09-07): adds portable MIT-licensed `autoreview`, with Astra medium and access-only Sol xhigh fallback. The complete helper and tests are maintained here; installation needs no external upstream checkout.
- **1.14.0** (2026-09-07): added the MIT-licensed `imagegen-frontend-mobile` adaptation; Codex routing defaults to GPT-6 Astra at `high` for execution, planning, review, and inherited agents; skill descriptions are concise and launcher mechanics live in a conditional reference.
- **1.11.0** (2026-08-26): recorded sessions in HOWTO, ruleset on `main`, teach-back script path relative,
  model table in orchestrator, landing changelog generated (`build-site.sh`).
- **1.10.0** (2026-08-26): orchestrator adopts codex-first lessons (escape hatches, live-worker check,
  verify beyond the diff, death diagnosis); `license:` in every skill; prose pass.
- **1.9.0** (2026-08-26): landing page (`site/index.html`), Pages source `examples/` → `site/`, only `main` remains.
- **1.8.2** (2026-08-26): `HOWTO.md` + rendered `site/howto.html` (per-skill usage with examples).
- **1.8.1** (2026-08-26): example report regenerated (FastAPI L3 61.7%, with provenance); Factory.ai
  attribution reduced to verifiable facts.
- **1.8.0** (2026-08-26): public-repo hardening: CI workflow, SECURITY.md, Dependabot, SHA-pinned
  actions, `npx skills add mneves75/skills` documented as primary install, maintainer-local path
  removed from `mneves-expert-review`.
- **1.7.0 / 1.6.0** (2026-08-26): `mneves-expert-review`, `mneves-eli5`.
- **1.5.0** shipped: adds `mneves-verify` (independent-verification skill) plus the
  repo's own ast-grep `as any` guard and a blocking pre-commit hook.
- Skills: `autoreview`, `imagegen-frontend-mobile`, `mneves-agent-readiness`, `mneves-eli5`, `mneves-expert-review`,
  `mneves-fable-orchestrator` (ships `codex-lane` + `codex-lane.test`), `mneves-superaudit`,
  `mneves-teach-back-srs`, `mneves-verify`.
- `tools/` is a Bun + TypeScript project with no external runtime deps; dev deps only (Biome,
  TypeScript, bun-types).

## Project Environment

From a read-only environment inspection on 2026-10-18 (an environment-inspector agent's
workspace-data scan plus source reading):

- Static GitHub Pages site in `site/`. No React Native, Expo, iOS or Android app, and no bundler.
- Build: `bash tools/scripts/build-site.sh` (generates `site/howto.html` and the landing
  changelog rows). Optional local preview:
  `python3 -m http.server 8000 --bind 127.0.0.1 --directory site`.
- `tools/` is the Bun workspace (readiness checker); see `AGENTS.md` Commands.
- Browser QA runs in an isolated browser, not a personal profile. There is no staging target;
  `.github/workflows/static.yml` publishes from `main` after CI passes on that commit; roll back
  with `gh workflow run static.yml -f ref=<earlier tag>`.

## Decisions that still bind

- **Collections are vendored, not ported.** A third-party pack that breaks the `skills/`
  invariants (TypeScript scripts, nested references, model ids) lives under `collections/` as a
  generated copy with its own license and pin. Rewriting it to the `skills/` rules would be a
  hard fork with manual syncs; regenerate from the source instead.
- **Naming and provenance.** Original skills use the `mneves-` prefix. Adapted third-party skills
  retain their upstream name, compatible license, copyright, and source. Directory name and
  frontmatter `name:` must match.
- **Skills are Markdown-first.** `autoreview` ships an isolated review CLI and its tests;
  `mneves-teach-back-srs` ships `srs_db.py`; `mneves-fable-orchestrator` ships `codex-lane`.
  These are distinct from the repository's `.githooks/pre-commit` guard. New skills should
  stay machinery-free unless a real executable is the point.
- **`VERSION`, the README badge, and the top `CHANGELOG.md` entry must agree.** Single source is
  `VERSION`.
- **The repo guards itself with ast-grep.** `rules/no-as-any.yml` rejects `as any` in TypeScript
  and `rules/no-as-any-tsx.yml` rejects it in TSX; `.githooks/pre-commit` enforces both and
  fails closed when ast-grep is absent. `unknown` + a narrowing guard is the sanctioned
  replacement.

- **Frontmatter stays on the Agent Skills spec.** CI runs `agentskills validate` (the reference `skills-ref` from PyPI since 1.41.0; the npm package
  of that name is an unrelated demo), which errors on
  any key outside `name`/`description`/`license`/`compatibility`/`metadata`/`allowed-tools`.
  Host-only fields (`context: fork`, `effort`, `paths`) are attractive but break the gate; the
  independence `mneves-verify` needs is stated in prose, not frontmatter.
- **A superseded in-flight routing change lives in `git stash` (2026-09-22)**, not in history:
  "Sol everywhere" was tried, then rejected in favour of Sol-executes / Astra-reviews.

## Lessons paid for

- **A model version in prose can be fiction.** 1.17.0–1.18.1 shipped "Opus 5.1" in the Defaults
  block and HOWTO; no such model existed. Name Claude seats by alias ("latest release") and
  check vendor model lists on every release.

- **README badge drift.** 1.4.0 shipped with the badge still pinned at 1.2.0 while `VERSION`
  read 1.3.0. Any version bump is three places, not one.
- **A skill is its description.** The frontmatter `description:` is the routing trigger agents
  read before loading anything; a description that doesn't name when-to-use makes the skill
  undiscoverable.

- **Shipped text must work from a stranger's clone.** 1.7.0 baked `~/dev/GUIDELINES-REF` into a
  skill's frontmatter `description:`; every installing agent was told to read a directory only
  the maintainer has. The public-repo scan is: no home paths, no machine layout, no client names.

## Known gaps

- Changelog links for 1.1–1.5 and 1.10–1.18.1 point at tags that do not exist on the remote
  (only v1.6.0–v1.9.0, v1.19.0, and v1.20.0 are tagged, checked 2026-09-22 with `git ls-remote`).
- `mneves75.github.io` (user site) does not exist as a repo; linking this project from it needs
  that repo to be created first.
- The previous release waivers expired on 2026-10-25T23:59:59Z. DEL-03, MNT-05 and SEC-13
  now have verified source evidence. The nine current production gaps are SEC-17, SEC-20,
  SEC-21, SEC-23, CMP-06, DEL-04, DEL-09, ASY-02 and OPS-04; the private exact-candidate
  decision packet holds their evidence requirements. Merge approval alone supplies no
  waiver reason or expiry. The reviewer-process deadline remains opt-in; provider retry
  ownership and a bounded process lifetime are separate claims.
