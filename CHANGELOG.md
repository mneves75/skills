# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.3.2] - 2027-01-01

Connects the catalog to the Portuguese CLAUDE.md builder and corrects the 3.3.1 release notes.

### Changed
- **Choose skills by task in the [CLAUDE.md builder](https://conhecendoia.com.br/claude-md/).** The install guide now links to the browser tool, which prepares a command for the selected skills.

### Fixed
- The 3.3.1 notes now include the Council change from PR #136. Skill behavior and routing are unchanged in this patch.

## [3.3.1] - 2026-12-30

Preserves review severity in rarely used code and includes Gemini in eligible Council sessions.

### Fixed
- **Reviewers preserve regression severity in rarely used callers, and eligible Council sessions include Gemini.** In `autoreview` and `full-stop`, a regression caused by the change keeps its grade. Reviewers grade a reachable security flaw by its impact. Unaffected paths and minor costs stay low priority.

### Changed
- **Council** includes Gemini Neon XHigh through `agy` when permitted. If the CLI reports a different model or omits its identity, the reply counts as missed.
- **Release records.** Records v3.3.0 in the readiness ledger, updates the version and README badge, and regenerates the site. The model IDs in the orchestrator’s Defaults block were verified again on 2026-12-30. Routing is unchanged.

## [3.3.0] - 2026-12-29

Adds the standalone Apache-2.0 `mneves-perf-cost-audit` skill (strictly read-only empirical performance, database/API/provider cost, and CI critical-path audit; `27 -> 28` root skills, `34` catalog-eval cases, `14` hard `71`-skill cases, `7` baseline-delta cases), folds `Auditoria 360`-inspired operational delivery, measurement-honesty, flakiness-budget, synthetic-regression, and Chesterton's-fence rules into seven existing skill files (hardened through `council` and two `gpt-6.3-astra` review rounds), folds the `v3.2.0` binding result into the readiness ledger and `MEMORY.md`, keeps orchestrator Defaults verified on `2026-12-29`, and regenerates `site/`.

### Added
- **`mneves-perf-cost-audit`** (`skills/mneves-perf-cost-audit/`, Apache-2.0): strictly read-only single-objective empirical audit of application/infrastructure performance, database/API/provider cost, and CI critical paths (+ `references/diagnostics-and-report.md`). Enforces safe redacted extraction (allowlisted non-secret configs, aggregate billing, sanitized command placeholders, `BLOCKED` when safe inspection is unavailable), up-to-30-day telemetry windows with incomplete-window disclosure, seven benchmark validity checks (equivalent controlled conditions, limiter profiling, confirming work ran, Amdahl/physical limits, alternated repeats distinguishing sample `max` from tail percentiles, independent wall vs billed compute measurement, and `N/A — missing billing data` unless both pricing and usage are verified), non-executing `EXPLAIN` (restricting `EXPLAIN ANALYZE` to proven side-effect-free `SELECT` reads on an authorized disposable local database), behavioral-equivalence invariants, Chesterton's-fence challenges, a 2-consecutive-negative-pass stop rule, and anti-inflation accounting (never summing overlapping gains). Benchmarked `4/4` `with_skill` wins (`+4` net delta, counterbalanced blinded `claude-opus-5-6` / `gpt-6.2-sol`) and `92/92` live routing probes prior to merging `v3.2.0`. Updated `README.md`, `HOWTO.md`, `AGENTS.md`, `PRODUCT.md`, `docs/skill-ledger.md`, `docs/skill-routing.md`, `tools/install-profiles.json`, `tools/scripts/install-skills.test.py`, `tools/catalog-eval/{cases,cases-hard,baseline-delta-cases}.json`, `skills/mneves-mode/references/playbook-audit.md`, and regenerated `site/` (`27 -> 28` root skills).

### Changed
- **Existing skill hardening (`67bd21c`)**: folds single-source operational rules into `mneves-fable-orchestrator` (resource-bounded concurrency, one heavy benchmark per machine, coordinator-only publication, no CPU-to-money extrapolation or summing overlapping gains), `mneves-verify` (separate `Performance, cost & CI` and `Flakiness` evidence rows with incomplete-window disclosure, untrusted telemetry/no-secrets/PII guard, and frozen flakiness repeat budgets), `untangle-codebase` + `references/checklists.md` (dynamic/config/script/consumer checks, mechanism-purpose rationale, fresh second-agent challenge for material uncertainty/risk when available and authorized, deduplicated removed-line counts), `mneves-agent-readiness` (proposal-first synthetic regression cases), `skills/mneves-mode/references/playbook-pr.md` (consolidated PR rule per coherent authorized delivery and merge-triggers-deploy check), and `skills/mneves-mode/references/playbook-audit.md` (measurement honesty).
- **Release docs & metadata**: keeps `skills/mneves-fable-orchestrator/SKILL.md` Defaults verified on `2026-12-29` with no model id or routing prose change; folds `v3.2.0` (`479b037e`, PR #134) into `docs/readiness/ledger.md` and `MEMORY.md`; updates `VERSION`, `README.md`, and regenerates `site/`.

## [3.2.0] - 2026-12-29

Adds the standalone Apache-2.0 `mneves-interaction-polish` skill synthesized from Shiply's `RT4EVCzqbpU` and hardened through `council` and two `autoreview` rounds (`26 -> 27` root skills, `32` catalog-eval cases), folds the `v3.1.1` binding result into the readiness ledger and `MEMORY.md`, re-verifies orchestrator Defaults on `2026-12-29`, and regenerates `site/`.

### Added
- **`mneves-interaction-polish`** (`skills/mneves-interaction-polish/`, Apache-2.0): standalone five-lever interaction-feel audit and polish procedure for existing web and mobile apps—rendered-inset concentric corner radii, async-only 4-state action feedback (delayed loading indicator, stable width/height, real double-submit guard, truthful recovery copy) with server-reconciled reversible Undo and hover/focus pause, tone-calibrated stationary-hitbox tactile press and optional mobile haptics, collision-aware origin-anchored overlays (immediately keyboard-inert when closed), widget-specific ARIA contracts (conditional menu focus restoration), and proven maintained platform primitives (`Base UI Drawer`, qualified `react-modal-sheet`, approval before installing)—plus reduced-motion parity and mutation-safe live interactive verification (`references/patterns-and-rubric.md`). Updated `README.md`, `HOWTO.md`, `AGENTS.md`, `PRODUCT.md`, `docs/skill-ledger.md`, `docs/skill-routing.md`, `tools/install-profiles.json`, `tools/scripts/install-skills.test.py`, `tools/catalog-eval/cases.json` (positive + full-redesign negative control), and regenerated `site/` (`26 -> 27` root skills).

### Changed
- **Release docs & metadata**: re-verifies `skills/mneves-fable-orchestrator/SKILL.md` Defaults on `2026-12-29` with no model id or routing prose change; folds `v3.1.1` (`75c496cf`, PR #131) into `docs/readiness/ledger.md` and `MEMORY.md`; updates `VERSION`, `README.md`, and regenerates `site/`.

## [3.1.1] - 2026-12-28

Eliminates quadratic worst-case paths found in the v3.1.0 full security audit (`Q1`, `Q2b`/`Q2c`, `C-1d` and sibling regexes in `release-contract-check.py`), adds the permanent `mvn --val verify` regression row, folds the `v3.1.0` binding result into the readiness ledger, and documents required CI checks on `main`.

### Fixed
- **Repeated YAML workflow aliases (`Q1`)**: `tools/lib/adapters/base.ts` (`collectStepRuns` / `extractWorkflowRunScripts`) deduplicates collected step `run` scripts via `seenScripts: Set<string>`, so repeated scalar aliases and mapping merges are lexed once (128 KB repeated-alias fixture: ~122 ms CPU vs 168 s reported in v3.1.0).
- **Gradle dry-run and exclusion scaling (`Q2b`, `Q2c`)**: `tools/lib/adapters/java.ts` replaces the per-flag full-map rescan in `applyGradleTestDryRun` with $O(1)$ per-flag epoch tracking (`globalTestDryRunEpoch` + per-task `{ dryRun, epoch }`) and indexes `-x` / `--exclude-task` entries in `GradleExclusionIndex` (317 KB 12,000-task dry-run fixture: ~20 ms CPU; 326 KB 12,000-task exclusion fixture: ~58 ms CPU).
- **Rewritten release-contract matchers (`C-1d`)**: `skills/mneves-ship-deploy/scripts/release-contract-check.py` rewrites `DEPLOY_COMMAND`, `ROLLBACK`, `WRITES_RELEASE_JSON` (all four branches, without `endpos`-induced word boundaries), `pushed_source` (`ls-remote`), `TAG_CREATE`, `readiness_failure_branch`, `lists_flag_as_available`, `iter_offers` case labels (preserving `case $in in ...` arms and last-alternative reporting), and literal `readiness` token scanning (`_scan_literal_readiness`, preserving quote and `-f` whitespace semantics) to avoid the tested 64 KB backtracking slowdowns while preserving Python 3.11+ compatibility.
- **Regression tests**: adds `["mvn --val verify", false]` and CPU-time regression tests for `Q1`, `Q2b` (plus epoch ordering edge cases), and `Q2c` in `tools/lib/adapters/source-checks.test.ts`, and adds `LinearTimePatterns` (64 KB adversarial probes + positive controls and v2 `release-contract` end-to-end checks for `B1`–`B4`) in `skills/mneves-ship-deploy/tests/test_release_contract_check.py`.

### Changed
- **Release docs & metadata**: re-verifies `skills/mneves-fable-orchestrator/SKILL.md` Defaults on `2026-12-28` with no model id or routing prose change; folds `v3.1.0` (`574fb96c`, PR #120) into `docs/readiness/ledger.md` and `MEMORY.md`; updates `VERSION`, `README.md`, and regenerates `site/`.
- **Branch governance**: adds active GitHub branch ruleset `"main: require CI checks"` on `main` requiring all six CI check runs (while keeping `"main: no force-push, no delete"` unchanged).

## [3.1.0] - 2026-12-26

Completes the actionable `plans/009` backlog across the readiness engine, CI, tooling, security audit hardening notes (`NV-2`, `H-1`, `H-5`, `H-6`, `H-7`, `H-11`, `H-12`), Dependabot PR #112 (`marked 18.4.4`), and explicit-only `agents/openai.yaml` metadata.

### Added
- **Static-only readiness mode (`DIR-01`)**: `tools/readiness-check.ts` adds `--static-only` (alias `--no-exec`) to skip every subprocess check (lint, build, test, `git`, and Gradle task listing), enforced in every subprocess runner across all adapters and documented in `--help`, `skills/mneves-agent-readiness/SKILL.md`, and `HOWTO.md`.
- **Rust and Java adapter parity (`DIR-01`)**: adds `test-isolation` (skipped when unverified), `auth-implementation`, `audit-logging`, `common-aliases` (line-bounded), `ci-tasks-aligned` (requires CI workflows invoking matching build/task commands), and `ab-testing` to `tools/lib/adapters/rust.ts` and `tools/lib/adapters/java.ts`, plus `no-unsafe-types` to `java.ts` (`no-deprecated-deps` remains unimplemented across adapters).
- **Unified local gate runner (`DX-02`)**: adds `tools/scripts/check-all.sh` mirroring the fast checks in `.github/workflows/ci.yml`, including read-only `site/` freshness, `deploy.test.sh`, `sync-pstack.test`, and strict `agentskills` validation (documented in `AGENTS.md`).
- **Targeted `cccc > 5` / regex tests (`TEST-02`/`TEST-03`)**: adds `tools/lib/scoring.test.ts`, `tools/lib/language-detection.test.ts`, `tools/lib/cli.test.ts`, `tools/lib/readiness/deps/package-json.test.ts`, and `tools/scripts/frontmatter.test.py` (wired into CI), plus regression tests for 6-language `--static-only`/`--no-exec` (CLI and direct adapters), parent-dir and `reports/../dotdot-out.json` symlink refusal, 4 MiB output capping, bounded concurrency/serial ordering/rejection, recursive Bazel detection, honest parity checks, quote-aware/embedded-separator workflow command parsing, oversized manifest discovery skips, linear-time regex handling, invisible/bidi/tag stripping, SRS `connect()` tightening/`-journal` refusal, and `install-cccc.py --cache-dir` integrity checks.
- **Explicit-only `openai.yaml` metadata (`DIR-02` root skills)**: adds `policy.allow_implicit_invocation: false` to `skills/full-stop/agents/openai.yaml` and creates `skills/mneves-ship-deploy/agents/openai.yaml`.

### Changed
- **Readiness engine consolidation & performance (`CORRECTNESS-03`, `CORRECTNESS-06`, `PERF-02`)**: removes 35 dead unregistered runner keys across `typescript.ts`, `python.ts`, `go.ts`, and `shared.ts`; replaces every remaining `grep -r`/`find`/`ls` shell call with pre-read bounded (1 MiB, no symlinks via `readBoundedText`) pure filesystem/source-scanning helpers in `tools/lib/adapters/base.ts` (`countSourceMatches` filters, `hasSourceMatch`, line-by-line `hasWorkflowMatch`, `run:`-scoped `hasWorkflowCommand`, `hasMatchingFileContent`) and `readdir`, preserving recursive Bazel `BUILD`/`BUILD.bazel` detection; memoizes dependency parsing per app via `getContextDependencies` (`ctx.depsCache`), runs static checks with bounded concurrency (6) followed by serial subprocess checks (`serial: true`), and reuses identical test runs via `runCachedCommand` in `tools/lib/check-registry.ts`.
- **CI caching, audits & Dependabot (`PERF-03`, `H-1`, `DEPS-01`)**: caches Bun, `skills-ref` pip, and the `cccc` release archive (`install-cccc.py --cache-dir`, validating non-symlink `cache_dir` before lookup/write and keeping SHA-256 verification on cache hits) in `.github/workflows/ci.yml` via `actions/cache@caa296126883cff596d87d8935842f9db880ef25` (`v5.1.0`), parallelizes `agentskills validate` with `xargs -P4`, adds `bun audit` to the `pstack watch-pr` CI step, and adds `pstack` Bun and `/.github/requirements` pip entries to `.github/dependabot.yml`.
- **Biome & dependencies (`DX-03`, PR #112)**: bumps `marked` from `18.4.2` to `18.4.4` (`tools/package.json` + `tools/bun.lock`), enables Biome `preset: "recommended"` (disabling `useLiteralKeys` for TypeScript `noPropertyAccessFromIndexSignature`) and formatting checks across `tools/` (excluding frozen eval JSON directories), updates `tools/biome.json` schema to `2.6.12`, and removes minor unused-import/template/regex warnings.
- **Release docs & metadata**: re-verifies `skills/mneves-fable-orchestrator/SKILL.md` Defaults on `2026-12-26` with no model id or routing prose change; folds `v3.0.4` (`9fa81828`) into `docs/readiness/ledger.md` and `MEMORY.md`; updates `VERSION`, `README.md`, `AGENTS.md`, `HOWTO.md`, `plans/009-improve-and-review-hardening.md`, `plans/README.md`, and regenerates `site/`.

### Security
- **Base-commit PR evidence guard (`NV-2`)**: `.github/workflows/ci.yml` `pr-evidence` now extracts and executes both `tools/scripts/check-pr-evidence.py` and `.github/pr-risk-policy.json` from `$PR_BASE_SHA` instead of the PR head checkout.
- **No-symlink output & notes reads/writes (`H-5`, `C-3`)**: `tools/readiness-check.ts` refuses symlink targets and every ancestor symlink from raw un-normalized path segments and from filesystem root (allowing macOS system root links `/var`, `/tmp`, `/etc` -> `private/...` only for non-final segments) for `--output`, `.readiness-notes`, and session-note JSON files, including external, `..`-prefixed, and `linkdir/../file` paths, opening the exact validated resolved path with `O_NOFOLLOW`.
- **Capped subprocess output (`H-6`)**: `tools/lib/command.ts` caps buffered `stdout` and `stderr` at 4 MiB per stream.
- **Unicode bidi & invisible-character stripping (`H-7`, `C-2`)**: `skills/babysit-pr/scripts/pr-wait` strips Unicode bidirectional, zero-width, soft-hyphen, BOM, and tag format characters (`\u00ad`, `\u034f`, `\u061c`, `\u200b-\u200f`, `\u202a-\u202e`, `\u2060-\u2064`, `\u2066-\u206f`, `\ufeff`, `\U000e0000-\U000e007f`) from untrusted PR output.
- **SRS database symlink refusal & permissions (`H-11`, `C-4`)**: `skills/mneves-teach-back-srs/scripts/srs_db.py` refuses symlinks on `.ai-learn`, `.gitignore`, `srs.db`, `-wal`, `-shm`, and `-journal`, creating `.ai-learn` as `0700` and DB files as `0600` on POSIX and stripping group/other bits on `connect()` without widening owner bits.
- **HTML template CSP (`H-12`)**: `skills/mneves-render/assets/document.html` adds a restrictive `Content-Security-Policy` meta tag (`default-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self' data:; base-uri 'none'; form-action 'none';`).
- **Bounded readiness file scanning & regex hardening (`C-1`, `C-1b`, `C-1c`, `C-10`)**: shared `readBoundedText` (`tools/lib/files.ts`) — backing `readText`, `readJson`, `shared.ts` `package.json` checks, and `deps/{package-json,go-mod,cargo-toml}.ts` (no direct `Bun.file(` reads outside `files.ts`) — rejects symlinks, special files, and files over 1 MiB before reading; `hasWorkflowCommand` parses workflows with `Bun.YAML.parse` (root mapping only, alias-safe, step `run` scripts only, ignoring `env.run`, folded non-commands, and multiline quoted strings), scans multiline shell scripts with a single unified iterative linear-time POSIX/Bash lexer (skipping POSIX heredoc bodies `<<`/`<<-` incl. empty quoted delimiters, logical-line `<<-` tab stripping, and unquoted backslash-newline continuations; recognizing split operators across continuations; preserving POSIX double-quote escapes; consuming balanced `${...}`, `$(...)`, `$((...))`/`((...))`, backtick, `$'...'`, and process-substitution boundaries; supporting comments, quoted env assignments, and real `\n` separators only), parses Cargo subcommands (`cargo build --bin test` rejected for `ci-runs-tests` and accepted for `ci-tasks-aligned`; `cargo help test`, `cargo test -- --list`/`--help`/`-h`, and `--help` rejected across both; `+toolchain`, `--nocapture`, and `nextest run` supported), normalizes Maven `-D`/`--define` skip properties and Gradle `--task`/`-x`/dry-run flags, shares `hasMakeTarget` across Rust and Java, and uses `hasJustRecipe` for Rust; Java CI, Rust alias, `parsePep508`, and `extractAppName` avoid quadratic backtracking.

## [3.0.4] - 2026-12-24

Fixes vetted `improve` and `code-review` findings across the eval harnesses, readiness parsers and adapters, skill helper scripts, pre-commit/setup tooling, and documentation.

### Fixed
- **Eval harness (`tools/scripts/eval_cli.py`)**: extracts shared `tool_use`, `ask_claude`, and `ask_codex` helpers for `routing-eval.py` and `catalog-eval.py`; ignores non-fatal Codex `item.type == "error"` entries with `severity == "warning"` while remaining fail-closed on non-warning errors and tools; passes `-c project_doc_max_bytes=0` in `routing-eval.py`; preserves raw stdout/stderr on Claude JSON decode errors and timeouts.
- **Readiness parsers, checks & tests (`tools/`)**: adds `hasMatchingFile` in `tools/lib/adapters/base.ts`; fixes `typescript.ts` `reproducible-builds` (includes `bun.lock`), `tests-exist` (skips vendored/hidden dirs), and `test-coverage` (includes `.c8rc.json`); replaces the hand-rolled TOML parsers in `pyproject.ts`, `cargo-toml.ts`, and `Cargo.toml` workspace/classification (`app-discovery.ts`) with prototype-safe `Bun.TOML.parse` (`tools/lib/readiness/deps/toml.ts`, preserving `Date` and native `Temporal.*` scalars, fixing multiline strings inside arrays, mixed quotes, and commented/described `[workspace]` strings); fixes `parsePep508` version specifiers after extras; fixes single-line `require (...)`, quoted module names, and `//` comment handling (incl. root `module`/`go`) in `go-mod.ts`; fixes `pnpm-workspace.yaml` (blank lines, comments, embedded `#` in unquoted paths) in `app-discovery.ts`; relaxes tight wall-clock ceilings (keeping the detached-daemon `Atomics.wait` fixture alive past the ceiling and verifying it is still running at timeout) and scrubs `RUSTC_WRAPPER` in flaky `tools/` Bun tests.
- **Skill executables**: stages temporary `0600` OAuth/default ADC credentials inside an ephemeral `TemporaryDirectory` (removed on exit; `Popen` `OSError` exits 3 cleanly) and sets `AGY_CLI_DISABLE_AUTO_UPDATE=true` in `skills/council/scripts/agy_member.py`, extracts `_record_step_update`/`_step_was_denied` helpers (checking `subagent_info` before `finish:DONE` and requiring `"permission denied"`), updates `SECURITY.md` and `council` docs, and adds `skills/council/tests/test_agy_member.py` (wired into CI); moves `PRAGMA journal_mode=WAL` to `init_db()` and closes connections in `finally` across `skills/mneves-teach-back-srs/scripts/srs_db.py`; guards empty/truncated audio windows and `-inf` silent audio in `skills/mneves-motion-film/scripts/{check_sync,music,loudness}.py`.
- **Tooling & hygiene**: falls back to `tools/node_modules/.bin/ast-grep` in `.githooks/pre-commit` (preserving non-negated scanner exit status so exit 1 matches are distinguished from launch errors, with clean/dirty fallback and exit-2 tests); guards `core.hooksPath` reads/writes to the checkout's own Git top-level and reports unset/custom/`.githooks` in `tools/scripts/init.sh` (with `init.test` cases); batches `marked` link extraction in `tools/scripts/check-catalog-hygiene.py`.

### Changed
- **Routing & docs**: replaces undefined `"flagship role"` wording with `"heavy executor, planner, or reviewer"` in `skills/mneves-fable-orchestrator/SKILL.md` (referencing step 2 from `The economy executor`), `HOWTO.md`, and `docs/usage-efficiency.md`; updates `tools/routing-eval/cases.json` to revision 20 (`O20` unchanged, `O21` clarified) and `docs/specs/routing-eval/progress.md`; adds the missing `mneves-bot-mncode-bridge` row to the `HOWTO.md` quick-pick table; updates `PRODUCT.md` (`twenty-three` -> `twenty-six`), `skills/autoreview/SKILL.md` provenance note (automatic Codex fallback disabled by default), `plans/README.md` (Plan 008 shipped + Plan 009 index), `MEMORY.md`, `docs/readiness/ledger.md` (`v3.0.2` and `v3.0.3` folds), and regenerates `site/`.

## [3.0.3] - 2026-12-24

Applies Dependabot dependency updates `#109`–`#112` across the GitHub Pages workflow and `tools/` dev dependencies, and rebuilds `site/`.

### Changed
- **GitHub Pages workflow (`#109`)**: updated `actions/upload-pages-artifact` in `.github/workflows/static.yml` from `v3` (`56afc609e74202658d3ffba0e8f6dda462b719fa`) to `v5.0.1` (`184611a949513b20f61dfa428290541c8711cfdf`).
- **`tools/` dev dependencies (`#110`, `#111`, `#112`)**: updated `@biomejs/biome` from `^2.6.4` to `^2.6.11`, `typescript` from `^5.9.3` to `^7.1.2`, and `marked` from `18.0.13` to `18.4.2`, with refreshed `tools/bun.lock`.
- **Site & release metadata**: rebuilt `site/howto.html` and `site/index.html` using `marked` `18.4.2` and bumped `VERSION`, `README.md`, and `MEMORY.md` to `3.0.3`.

## [3.0.2] - 2026-12-24

Adds effective cost-per-task and reasoning-effort discipline to `mneves-fable-orchestrator`, aligns its usage guides, and folds `v2.9.1`–`v3.0.1` release records into the readiness ledger.

### Changed
- **`mneves-fable-orchestrator` cost-per-task routing**: `skills/mneves-fable-orchestrator/SKILL.md` now instructs coordinators to judge seat cost by expected tokens, turns, and wall time per accepted task rather than per-token list price alone, keep the economy executor off maximum reasoning effort for open-ended/multi-turn/deep-reasoning work (escalating to an ordinary worker or heavy executor instead), and avoid dialing flagship roles down to minimal effort when coding or deliverable quality suffers. Defaults re-verified on `2026-12-24` with no model id change.
- **Guides & site**: added matching guidance in `HOWTO.md` and `docs/usage-efficiency.md`, updated `tools/routing-eval/cases.json` to revision 19 (`O20`, `O21` and cleared stale revision-18 flags) with notes in `docs/specs/routing-eval/progress.md`, folded shipped `v2.9.1`–`v3.0.1` binding records into `docs/readiness/ledger.md` and `MEMORY.md`, and rebuilt `site/howto.html` and `site/index.html`.

## [3.0.1] - 2026-12-22

Fixes the partial-execution verdict gap (`LOW-01`) reported in the `v2.8.0` cross-model review of `chaos-engineering`.

### Fixed
- **`chaos-engineering` partial-execution verdict (`LOW-01`)**: `skills/chaos-engineering/SKILL.md` now requires accounting for every planned in-scope attack (executed, `INCONCLUSIVE`, or explicitly removed from scope with a documented reason), reports `incomplete` rather than `passed` if any intended attack went unexecuted (undiscovered, skipped, or omitted by the runner), and preserves `found-bugs` precedence.
- **Report template & guide alignment**: added `unexecuted <u>` and the verdict precedence reminder to `skills/chaos-engineering/references/vectors-and-report.md`, updated step 3 in `HOWTO.md`, and rebuilt `site/howto.html` and `site/index.html`.

## [3.0.0] - 2026-12-22

One skill per objective: 30 root skills become 26. Breaking, because four installable names are gone.

### Removed
- **Three YouTube format skills**, merged into `mneves-youtube-decision-system`:
  `mneves-explainer-documentary`, `mneves-shorts-2d-in-3d` and `mneves-shorts-mechanism-inside` are
  now `references/format-*.md` there, with their worked examples unchanged. Ask for the video as
  before; with a settled topic the skill starts at the script.
- **`imagegen-frontend-mobile`**, archived in `archive/` with its license. Its file is named
  `ARCHIVED.md`, so no installer or agent finds it.
- **`council` review mode**. Reviewing a change belongs to `autoreview`; the council argues about
  plans only.

If you installed one of the four, take it out the way you put it in; a copy left behind keeps loading:
- **skills CLI, in a project**: run `npx skills@latest remove <name>` there. For the video formats, then run
  `npx skills@latest add mneves75/skills --skill mneves-youtube-decision-system`, which also updates an
  existing copy.
- **skills CLI, user-wide**: the same two commands with `-g`.
- **git clone**: `git -C <dir> pull` removes the four folders and updates the YouTube skill.

### Changed
- **Catalog evals**: four new cases check that each merged video format selects the YouTube skill
  and that reviewing a diff selects `autoreview`, not `council`.
- `mneves-mode` routes video work to the YouTube skill.

## [2.9.2] - 2026-12-22

### Fixed
- Readiness help shows the launcher or the standalone binary that users can actually run.
  A missing `bun` or `bunx` now gets its own diagnostic for JavaScript and TypeScript checks.
  The affected check still fails, so a missing tool cannot improve a score.
- The routing evaluation history for revision 18 identifies the final 2.8.0 baseline and
  includes O12 among the clarified cases. The cases and their expected answers are unchanged.

## [2.9.1] - 2026-12-22

### Fixed
- The readiness checker keeps progress out of redirected reports. Markdown displays project
  text as code, HTML shows control characters as escapes and JSON preserves the original values.
  The launcher preserves trailing newlines in the assessed directory name.
- The release script treats the records directory as a literal path and refuses the checkout root.
  It requires a nonempty list of site files before merging and limits each download to 60 seconds.
- Autoreview derives the model defaults in its command help from the same settings it uses at runtime.

## [2.9.0] - 2026-12-22

### Changed
- **Claude Opus 5.6** (`claude-opus-5-6`, released 2026-12-21) replaces Opus 5.5 in every Claude Opus seat;
  effort levels stay as they were.
  - Orchestrator Defaults (`skills/mneves-fable-orchestrator/SKILL.md`): the main session alias. Every id
    was re-verified on 2026-12-22 against live lists from Claude Code 2.1.355, Codex, OpenCode and
    Antigravity. On Claude Code 2.1.355 the `sonnet` alias resolves to Sonnet 5.6 on most plans
    unless the host pins another release. The block's introduction now says that a reasoning level
    belongs only to the value it is written with, because one eval sample gave the plan advisor the
    other column's level.
  - autoreview (`skills/autoreview/scripts/autoreview`): the `claude` engine defaults to
    `claude-opus-5-6` at high effort and needs Claude Code 2.1.354 or later for it.
  - `tools/scripts/{routing,catalog,baseline-delta}-eval.py` run on `claude-opus-5-6`; routing-eval
    revision 18 updates O1, O3, O6, O9, P7, P9 and their anchors, marks O2, O5 and O12 clarified, and
    clears 11 `changed` flags that dated from 2.3.4, so the control runs against the previous release.
  - pstack adaptation `20`: Pi's `opus` alias resolves to `anthropic/claude-opus-5-6`.
- pstack adaptation `21`: `technical-writing` drops its controlled-language layer (fixed sentence
  lengths, one-meaning vocabulary, no "-ing" words), following the
  [Opus 5.6 prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#writing-style),
  which advises removing outdated style rules that make writing harder to read. One action per
  instruction, the warning before its step, and full sentences that keep their articles stay.

### Security
- **`tools/scripts/deploy.sh`** counts a gate record only when it is the operator's own untracked file.
  It refuses the release when Git tracks any file under the records folder, in the checkout, in `HEAD` or
  in the candidate, including names that differ only by case or Unicode form, and links. It also reads
  both records again right before the merge and before the tag, and stops if either one changed. A tag
  push that failed can be retried with `--tag`: the script reuses its local tag when the target and the
  message match. `deploy.test.sh` covers each case. First reviewed in #87 and #89.
- **The readiness checker starts through `tools/readiness-check.sh`.** Bun reads `bunfig.toml`,
  `tsconfig.json`, `jsconfig.json` and `.env` from the folder it starts in, and the first three can name
  code to run, so assessing a folder ran that code even with `--help`. The launcher starts Bun in
  `tools/` and the checker then moves to the assessed folder. Replace
  `bun --bun <clone>/tools/readiness-check.ts` with `<clone>/tools/readiness-check.sh` in scripts and
  aliases: a direct start now exits 2 and names the launcher. The checks still run the project's own
  tools, so assess only repositories you trust, or use a sandbox.
- **pstack adaptation `22`: `watch-pr`, `ship-pr` and `statechart`'s Bun fallback start Bun in their own
  folder.** They had the same flaw: reading a pull request's status from a contributor's checkout could
  run code from it. The commands and their options are unchanged.
- **pstack adaptation `23`: `statechart` on Deno ignores `deno.json`.** A checkout that holds the installed
  skill could use that file to swap the script's modules. A `--view` module no longer gets an import map
  from its own `deno.json`.
- **pstack adaptation `24`: `watch-pr` and `ship-pr` verify the package they install.** The first run could
  use the workspace of a checkout around the skill, with its install scripts, scanner and package
  overrides. It now downloads the pinned `commander` release, checks it, and runs no package manager.
- **Five programs print text from the project they inspect as plain text:** the readiness checker,
  `release-contract-check.py`, `check-pr-evidence.py` and, through pstack adaptation `25`, `watch-pr` and
  `statechart`. An app or file name, a GitHub comment or a spec's string could add lines, such as a forged
  `PASS`, or send control codes to the terminal. Those characters now appear as `\uXXXX`, and the readiness
  checker's and `statechart`'s Markdown reports stop links, HTML and markup in such text from taking effect. JSON values are the same. A `package.json` whose `name` is not
  text no longer stops the readiness checker.
- **CI's shell syntax step checks every listed file.** `bash -n a b` reads only the first one.
- **Bun 1.5.0** is the version CI runs and the minimum for `tools/` (was 1.4.4). `bun run compile` in
  `tools/` builds an optional standalone checker with Bun's experimental ahead-of-time compiler.

## [2.8.0] - 2026-12-22

### Added
- **`chaos-engineering`** (`skills/chaos-engineering/`, adapted from `samsantosb/ship-it` at `546a9459`, MIT): standalone diff-scoped local adversarial test writer with strictly read-only production code, 100% synthetic local execution, an 8-vector catalog and report template (`references/vectors-and-report.md`), domain-criticality severity anchor, `KILLED`/`SURVIVED`/`INCONCLUSIVE` classification with a defense-lawyer test, 3-round and 2-try inconclusive caps, and curated regression routing. Updated `README.md`, `HOWTO.md`, `AGENTS.md`, `NOTICE`, `docs/skill-ledger.md`, `docs/skill-routing.md`, `tools/install-profiles.json`, `tools/scripts/install-skills.test.py`, and regenerated `site/` (`29 -> 30` root skills).

### Changed
- **`skills/mneves-agent-readiness/references/context-file-template.md`**: added a `## Domain criticality` section to the template so repositories can anchor what counts as critical severity.
- **`skills/mneves-mode/references/playbook-decide.md`**: added a bounded 5-keyword redundancy scan (literal search, stop at 11th match, no recursive expansion) before proposing new modules, schemas, or abstractions.
- **`skills/mneves-mode/references/playbook-build.md`**: added an optional `chaos-engineering` bullet under Review for critical or edge-case changes.
- Orchestrator Defaults (`skills/mneves-fable-orchestrator/SKILL.md`) re-verified against live vendor model lists on `2026-12-22` with no model id change.

## [2.7.0] - 2026-12-19

### Added
- **Repository governance and templates** (`.github/CODEOWNERS`, `.github/ISSUE_TEMPLATE/decision-locked-ticket.md`,
  `.github/pull_request_template.md`, `.github/pr-risk-policy.json`): owner review on control-plane
  paths, decision-locked ticket template (one issue per PR), evidence-oriented PR template, and a
  declarative risk policy (`high_risk_paths`, `verification_paths`, `ui_paths`, `motion_paths`,
  `weakening_patterns`).
- **PR evidence and verification-integrity guard** (`tools/scripts/check-pr-evidence.py`,
  `tools/scripts/check-pr-evidence.test.py`, CI job `pr-evidence` in `.github/workflows/ci.yml`):
  standalone Python 3.11+ stdlib check validating a single blank-line-isolated column-0 ```` ```pr-evidence ```` JSON
  block (`schema: "pr-evidence-1"`) with strict duplicate-key and exact-key checks (`proof_commands`,
  `risk_gate`, exact lowercase ASCII `weakening_exceptions`, conditional `ui_evidence`,
  `motion_evidence`, and `negative_control` with `failed_as_expected: true`), added-line weakening
  pattern checks, and server-side `high-risk-human-gate` classification with untrusted PR inputs
  passed via `env:`.
- **Just-in-time path-triggered skill hook** (`tools/scripts/skill-route-hook.py`,
  `tools/scripts/skill-route-hook.test.py`, `.claude/skill-triggers.json`): portable Claude Code
  `PreToolUse` hook emitting `additionalContext` on matching edits and `permissionDecision: "ask"`
  on sensitive control-plane files, wired into `.claude/settings.json` alongside static `ask` rules.

### Changed
- **Workflow hardening across skills and playbooks**:
  - `skills/full-stop/SKILL.md`: upfront decision lock, isolated worktree runtime handles,
    dynamic proof for motion UI, ban on weakening/skipping checks or blind sleeps, 2-attempt repair
    cap, and explicit server-side merge-gate boundary.
  - `skills/babysit-pr/SKILL.md`: verification-integrity guard and merge-queue / merged-tree
    re-verification note for parallel PR streams.
  - `skills/mneves-verify/SKILL.md`: note that CI artifact presence proves format only, require
    video/multi-frame proof and physical-device checks for motion/mobile UI, and treat clean-state
    data checks as `NOT TESTED` for upgrade/rehydration compatibility.
  - `skills/mneves-fable-orchestrator/references/t3-dispatch.md`: parallel runtime isolation and
    merge ordering guidance (dedicated simulator UDID, port, data dir, dependency order, Merge Queue).
  - `skills/mneves-mode/references/playbook-{build,pr,refactor,release}.md`: decision locking,
    server-side merge gates, periodic coherence passes + recurrence-gated mistake promotion
    (`>= 2` occurrences via `correct`), and physical-device/human coherence checks before mobile/UI releases.
  - `skills/mneves-agent-readiness/SKILL.md`: include `CODEOWNERS`, PR evidence/integrity gates,
    JIT skill hooks, and recurrence-gated mistake promotion under `ITERATION`.
- **Docs** (`CONTRIBUTING.md`, `docs/skill-routing.md`, `AGENTS.md`): document server-side branch
  protection, required reviews, required checks (`check`, `pr-evidence`), Merge Queue, and the JIT
  path-triggered hook contract.
- Orchestrator Defaults (`skills/mneves-fable-orchestrator/SKILL.md`) re-verified against live vendor
  model lists on `2026-12-19` with no model id change.

## [2.6.0] - 2026-12-16

### Added
- Coordinate T3 Code work from one session (`skills/mneves-fable-orchestrator/references/t3-dispatch.md`)
  and measure complete main-agent usage by workspace (`docs/usage-efficiency.md`).
  The read-only `tools/scripts/t3-usage.py` reports coverage separately from token counts and
  excludes partial turns. Child usage is outside those totals.

### Changed
- Use GPT-6.3 Astra for Codex coordination, planning, advice, code review and frontend review
  (`mneves-fable-orchestrator`, `autoreview`, `collections/pstack` adaptation `19-astra-routing.patch`).
  Keep Sol for implementation, Sonnet for routine Claude edits and Haiku for read-only summaries.
  Use `high` reasoning effort for `claude-opus-5-5`, preserve caller and host phase-policy overrides,
  and require a model other than the builder for independent review.
- Switch the economy executor seat to DeepSeek V4.1 Flash 1214 (`opencode-go/deepseek-v4.1-flash`,
  `high` reasoning) via `pi`, OpenCode Go CLI, or T3 delegation on approved repositories without
  client, personal, or regulated data.
- Align the pstack Codex and Pi mappings (`poteto-mode/references/{codex,pi}-tools.md`),
  portable review command and routing controls (`tools/routing-eval/cases.json`,
  `docs/specs/routing-eval/`). Review prompts ask for missing viewport evidence and reproducible
  clipping reports; a policy denial stops the action even if another provider is available.
- **`council`** (`README.md`, `HOWTO.md`): document the Antigravity `agy` member alongside Claude,
  Codex, and `pi` in the root catalog and prerequisites.
- Orchestrator Defaults (`skills/mneves-fable-orchestrator/SKILL.md`) re-verified against live vendor
  model lists on `2026-12-16`.

### Fixed
- Restrict manual GitHub Pages publications and their reruns to the repository owner
  (`.github/workflows/static.yml`, `SECURITY.md`, `CONTRIBUTING.md`, `AGENTS.md`, `README.md`,
  `docs/readiness/plan.md`, `tools/scripts/check-pages.test.py`).
- Preserve `autoreview` effort validation for explicit model overrides.
- **`council`** (`scripts/agy_member.py`): validate positive `--timeout`, enforce a monotonic
  overall deadline across launch and `communicate()`, bound `--print-timeout` within `--timeout`,
  close subprocess streams safely on Python 3.11 timeout races, and send process-group `SIGKILL`
  cleanup in `finally` on normal return, timeout, error, and handled signal termination (`SIGTERM`, `SIGINT`, `SIGHUP`, preserving `SIG_IGN` for `SIGHUP`).

## [2.5.0] - 2026-12-16

### Added
- **`mneves-bot-mncode-bridge`** (`SKILL.md`): bidirectional notice bridge between mncode threads and OpenBot conversations. Outbound notices carry the originating thread id (`mncode origin: thread <id>`) so user-approved OpenBot replies can return to the same thread with `mncode thread send`, including `/btw` side-chat behaviour when the thread is busy.

### Changed
- Site catalog (`site/index.html`, `site/howto.html`), `README.md`, `HOWTO.md`, `AGENTS.md`, `docs/skill-ledger.md`, `docs/skill-routing.md`, and `tools/install-profiles.json` updated for 29 root skills.

## [2.4.0] - 2026-12-16

### Added
- **Five portable OpenBot-originated skills (`23 -> 28` root skills):**
  - **`mneves-youtube-decision-system`** (`SKILL.md`, `references/reference-and-diagnostics.md`): six-stage decision-engineering workflow for YouTube long-form and Shorts (revealed-preference floor/ceiling + demand stacking, anti-overfitting packaging, 4 Ps hook, acceptance-criteria scripting prioritizing satisfaction over raw retention, and post-publish analytics diagnosis).
  - **`mneves-openbot-routine-pre-wake-checks`** (`SKILL.md`): fail-open compiled Go `checkScript` and Executor code-mode batching workflow for scheduled OpenBot routines to skip idle cycles at zero tokens.
  - **`mneves-explainer-documentary`** (`SKILL.md`, `references/gears-example.md`, `references/reference-study.md`): Vox-style journalistic explainer documentary scripting and audiovisual direction from verifiable primary sources.
  - **`mneves-shorts-2d-in-3d`** (`SKILL.md`, `references/threejs-prompt-and-example.md`): 50–62s vertical 9:16 micro-stories pairing expressive 2D cutout characters with textured 3D worlds, word-by-word captions, and cross-section reveals.
  - **`mneves-shorts-mechanism-inside`** (`SKILL.md`, `references/stamp-example.md`, `references/llm-engine-example.md`): 28–32s retro-3D arcade-style vertical engineering Shorts with stepped slow-motion, numbered cards, Fresnel X-ray views, exponential speed ramp, and seamless loop.
- **`council`** (`SKILL.md`, `references/invocations-and-prompts.md`, `scripts/agy_member.py`): adds a prompt-only Gemini member through Antigravity `agy`, defaulting to `gemini-4-neon-high`.
  - **How it runs:** the prompt goes in as stream-json on stdin, and `agy` runs with `--sandbox --disable-slash-commands` and session-only strict settings that deny every tool, from an empty workspace. Its isolated HOME links only the macOS Keychains, so no hooks, plugins, MCP, global rules or repository instructions load and no credential file is copied.
  - **When a reply counts:** only in strict mode, with no tool step completed and no denied action cutting the turn short.
  - **Why prompt-only:** agy 1.5.30 denies `read_file` even when it is allowed, so prompts must carry every file.
  - **Verified:** in a neutral probe, the valid case came back right with no tool calls. A prompt that asked for tools had read, command and write all denied, and no file was created.

### Changed
- **`mneves-fable-orchestrator`** (`references/codex-dispatch.md`): documents the macOS Codex Seatbelt Chrome `SIGABRT` boundary rule.
- Site catalog (`site/index.html`, `site/howto.html`), `README.md`, `HOWTO.md`, `AGENTS.md`, `docs/skill-ledger.md`, `docs/skill-routing.md`, and `tools/install-profiles.json` updated for 28 root skills.
- Readiness ledger folds the `2.3.4` binding run (cursor `6b724d1`); Orchestrator Defaults re-verified on `2026-12-16` with no model id change.

## [2.3.4] - 2026-12-10

### Changed
- **`mneves-security`** (`references/audit.md`, `references/attack-classes.md`, `references/launch-controls.md`): require PostgreSQL RLS isolation to use `ENABLE` + `FORCE ROW LEVEL SECURITY`, transaction-local tenant context (`set_config(..., true)`), and separate `NOSUPERUSER` `NOBYPASSRLS` table-owner/migrator and non-owner runtime `LOGIN` roles where neither the runtime login nor any role it can assume via `SET ROLE` has `SUPERUSER`/`BYPASSRLS` or direct/inherited tenant-table ownership (covering PG 15 `'MEMBER'` and PG 16+ `'SET'`/`'USAGE'` chains, plus `SET ROLE NONE` / `RESET ROLE` escalation from in-session `SET ROLE <nologin>`).
- **`mneves-security`** (`references/deploy-gate.md`): cap deploy-gate review/fix loops at 2 rounds before owner escalation and allow focused non-runtime delta re-checks for docs/comment/test-only follow-ups.
- Readiness ledger folds the 2.3.3 binding run (cursor `e92170d`); Orchestrator Defaults remain verified on 2026-12-10 with no model id change.

## [2.3.3] - 2026-12-10

### Fixed
- **`autoreview`** (`skills/autoreview/scripts/autoreview`): encode the Codex `projects` trust override as an inline TOML table (`projects={"<repo>"={trust_level="untrusted"}}`) instead of a dotted quoted key (`projects."<repo>".trust_level="untrusted"`), fixing `codex-cli 0.175.0` rejection of repository and temporary paths containing `.`. Add unit and real-sandbox controls proving a malformed `.codex/config.toml` under a trusted dotted path is blocked.

### Changed
- Readiness ledger folds the 2.3.2 binding run (cursor `519711c`); Orchestrator Defaults remain verified on 2026-12-10 with no model id change.

## [2.3.2] - 2026-12-10

### Changed
- `AGENTS.md` Run notes no longer point agents at the closed tstack review record (released in 1.45.1); the routing work record and the routing eval remain the live multi-session records.
- Orchestrator Defaults re-verified against vendor model lists on 2026-12-10; no model id changed.
- README version badge matches `VERSION` again (it stayed at 2.3.0 through 2.3.1).
- Readiness ledger folds the 2.3.0 binding run (cursor `5c30406`); 2.3.1 shipped without a binding record, and the 2.3.2 gate audits from 2.3.0.

## [2.3.1] - 2026-12-07

### Changed
- **`mneves-verify`** elevates UI/CUA checks to require desktop + mobile renders graded out-of-loop by an orthogonal VLM/model family distinct from the builder against a frozen rubric (captures + accessibility tree + error/empty states), never builder self-grading.
- **`mneves-security`** (`references/audit.md`) adds four OWASP Agentic 2026 / self-evolving workflow audit controls under *Conditional AI, agentic and mobile surfaces*: persistent-memory trust isolation (`ASI06`), skill/tool supply-chain inspection (`ASI04`), evaluator orthogonality & control-plane immutability (`ASI10`), and trajectory rollback governance.
- **`reflect`** (`collections/pstack/skills/reflect/SKILL.md` + `collections/pstack/adaptations/18-reflect-canary-first-graduation.patch`) enforces strict canary-first, deterministic-guard-second, prose-last graduation order when converting session failures into workflow updates.
- Orchestrator Defaults re-verified against vendor model lists on 2026-12-07; no model id changed.

## [2.3.0] - 2026-12-05

### Changed
- **council review mode** grades each finding itself. A code path the change does not affect, a
  rare or hypothetical case, a small cost, extra compatibility or a bare request for more tests is
  a nit, whatever label it came with; a regression the change causes in a caller it affects keeps
  its grade, however rarely that caller runs, and a security flaw an attacker can reach is graded
  by its impact, never as a rare case. The lead fixes only agreed blockers and shoulds and declines nits as follow-ups.
  It never adds tests, guards or helpers to satisfy a nit or raise a score. `ledger.md` records
  each finding's outcome across rounds.
- **council review mode** stops sooner. A round that returns only nits, by the lead's grading,
  ends the loop; any fix for a blocker or should, in code or docs, still gets a fresh round
  unless the round cap or the scope stop ends the loop first, and then the answer reports that
  fix as unreviewed.
  A measured scope stop compares the diff with `scope-baseline.txt`, saved before the first
  round. When review fixes more than double its changed lines, or touch a new file for anything
  but a blocker, the loop ends and the user gets the growth, the ledger and the open findings
  instead of another round.
- **council review prompt** shows members the diff's size before round 1 and now. Members name
  the fix for unnecessary code or tests (delete, trim or fold) and treat paths the change does not
  affect, rare cases, small perf and extra compatibility as nits, but keep the grade of a regression
  in a caller the change affects and grade an attacker-reachable flaw by its impact. They ask for a new test only with a named realistic
  regression, and do not deduct points for missing permanent tests on narrow fixes the lead's
  proof covers (from tstack `1a1d7b07`).
- Orchestrator Defaults re-verified against the vendor model lists on 2026-12-05; no id changed.
- The readiness ledger records the 2.2.2 and 2.2.3 production bindings.

## [2.2.3] - 2026-12-02

### Security
- **mneves-ship-deploy (`assets/release.sh`):** `check_pin()` now parses `package.json` with
  `python3 -I` and allowlists `packageManager` to `npm`, `pnpm`, `yarn`, or `bun` with a valid
  semver pin before invoking `--version`, preventing arbitrary executable invocation during
  `--check`.
- **babysit-pr (`scripts/pr-wait`):** `required_checks()` now percent-encodes the PR base branch
  with `urllib.parse.quote(base, safe="")` so slash- or hash-named protected branches no longer
  hit HTTP 404 and silently drop required checks; `Watcher.say()`, `fail()`, and `log()` strip
  C0/DEL/C1 control characters centrally at every stdout/stderr boundary.
- **Collection sync (`tools/scripts/sync-pstack.py`):** `check_provenance()` validates
  `upstreamPath` and every `exclude` entry as strict relative paths without wildcards or pathspec
  magic, checks that `upstreamPath` exists at `official["commit"]`, and uses `:(literal)` /
  `:(exclude,literal)` pathspecs so an empty or wildcard exclude cannot mask upstream drift.
- **mneves-ship-deploy (`scripts/release-contract-check.py`):** `probe()` and `Repo._read()` use
  `os.lstat()`, repository-root containment checks, and `O_NOFOLLOW` + `fstat()` so symlinks
  pointing outside the repository are refused as non-regular files.
- **mneves-render (`scripts/check_ast.py`):** `check_destination()` rejects leading/trailing
  whitespace (raw or percent-decoded), `\\` prefixes, and scheme-less destinations with a netloc,
  closing the leading-space / `%20//` network-relative URL bypass.
- **mneves-fable-orchestrator (`tools/codex-lane`):** sanitizes C0/DEL/C1 terminal control
  sequences before printing `$LAST` on `start`, `next`, `fork`, and `last`, and confines
  `cmd_last` to regular non-symlink files inside `LANE_DIR`.
- **autoreview (`scripts/autoreview`):** wraps printed `branch`, `ref`, and `dry_run_preflight`
  failure messages with `display_escape()`, and guards `source_tree_snapshot()` against following
  symlinks at `160000` gitlink paths.

### Fixed
- **autoreview:** isolated subprocesses (`run`, `run_with_heartbeat`, `run_with_stream`) now bind
  `stdin=subprocess.DEVNULL` when `input_text is None` instead of inheriting caller stdin (fixes
  hangs on `--engine kimi`), `THINKING_LEVELS_BY_ENGINE["pi"]` accepts `"max"`,
  `claude_cli_model_selector()` preserves context suffixes such as `claude-fable-5[1m]`,
  `test-review-harness.{py,ps1}` includes `agy`, and `references/engine-selection.md` removes
  hardcoded CLI/model pins outside the Defaults block.
- **mneves-ship-deploy:** `gate_verdict()` scopes `.scratch/security-gate/` to `$UNIT`, refuses
  symlinks, and requires empty waivers for `PASS`; `version_at()` parses `package.json` via JSON
  and validates `X.Y.Z` on staging; `release.json` escapes every string field; `key_line()` fixes
  single-line JSONC `env` lookups.
- **mneves-motion-film:** `check_sync.py` uses exact `fractions.Fraction` modulo for beat-grid
  checks and validates cue kinds even without `--sfx`; `contact.py` adds `--count` and `build.py`
  uses `--count 15` (and documents `thumbs-01.png`); `check_facts.py` rejects empty/non-string
  copy text; `capture.py` is executable (`0755`).
- **mneves-teach-back-srs:** `add_card()` checks `--session-id` before insert and raises a clean
  `SrsError` instead of an unhandled `sqlite3.IntegrityError` traceback; `README.md` quotes
  `"$SCRIPT"`.
- **Skill docs & HOWTO:** fixed `mneves-fable-orchestrator/references/codex-dispatch.md`
  (`--no-checkout` / `--dataset` / `--prompt-file` guidance and `-c core.fsmonitor=false`) and
  `README.md` (`economy executor`), `babysit-pr` `DIRTY` wording, `mneves-handoff` fallback and
  temp-file `trap`, `mneves-expert-review` wording, `mneves-production-readiness` (`<unit>/` path
  and waiver note placement), `mneves-security/references/sources.md`, and `HOWTO.md` `Procedure`
  links.

## [2.2.2] - 2026-11-28

### Fixed
- **mneves-mode merge step:** the lease-guarded delete goes to the remote whose push URL is the
  PR's repository, so in a clone with several remotes a same-named branch at the same SHA on another
  remote is never the target. That remote must have exactly one push URL (`git remote get-url
  --push --all`), since a push goes to every push URL; when none qualifies, the branch is kept.

## [2.2.1] - 2026-11-28

### Fixed
- **pstack `how`:** adaptation 15 names the Claude Code equivalent of `readonly: true`, the
  read-only `Explore` agent; Claude Code's `Agent` tool has no `readonly` parameter, so the
  `general-purpose` agent upstream named kept write access. Other hosts keep their mappings.
- **pstack adaptation 16:** `poteto-mode` skips, and names, a route whose bundled skill a trimmed
  install does not carry instead of improvising it; `reflect` runs its transcript finder from its
  own `scripts/` folder, where a standalone skill install puts it, not from a plugin root.
- **pstack adaptation 17:** `reflect` quotes the paths of its two scripts, so an install folder
  whose path contains a space runs the skill's own scripts, never a file at a prefix of that path.
  Patch 16's header now names itself 16, and the collection README and skill ledger count and
  attribute patches 15 to 17 correctly.
- **mneves-mode merge step:** removes the worktree and local branch with `git branch -d`, and deletes
  the remote branch only for a non-fork PR this session opened, with no dependent PR, in one
  compare-and-delete push (`--force-with-lease` on the merged head SHA, with the full `refs/heads/`
  ref so a same-named tag is never the target); otherwise keeps and reports it.

## [2.2.0] - 2026-11-27

### Changed
- **mneves-mode v3:** an explicit-only operator mode (`/mneves-mode` or "use mneves mode") that
  frames a task, reconciles with origin first, opens one `references/playbook-<phase>.md` per
  phase (build, refactor, audit, decide, PR, release, artifacts) and runs the gates in a fixed
  order from test first to release and cleanup. Third-party siblings move to
  `references/optional-siblings.md`, each with a public source and a fallback. Codex gets
  `agents/openai.yaml` with `allow_implicit_invocation: false`. The no-router probe scored 68/68
  on the frozen router cases, so v3 carries no routing tie-breakers. `references/playbooks.md`
  is replaced by the per-phase files.
- **Release order:** mneves-mode runs the readiness gate before staging and production deploys,
  tags only after the deploy proves the release live, and names each target's tag (`ship-staging`
  applies the beta tag and stops; production gets `vX.Y.Z`), matching `mneves-ship-deploy`.
- **Routing rule (`AGENTS.md`):** an explicit-only router may name skills and order phases; no
  skill may need it to be discovered or run.
- **mneves-fable-orchestrator:** the agy review fallback in `codex-dispatch.md` takes its model
  from the Defaults block instead of naming one.

### Added
- **Rot guard:** `check-catalog-hygiene.py` fails when an inline code span in mneves-mode's
  `SKILL.md` or `references/` names a skill that does not resolve to this repository or an
  `optional-siblings.md` row. It reads a span that is a name, a `/name` or `$name` command (with
  or without arguments), a `plugin:name`, or a path into a skill (`skills/name/...`,
  `name/SKILL.md`, `name/references/...`, `name/`), across a line break and with surrounding
  quotes or punctuation. It also fails on a sibling row without a source or with a placeholder
  fallback, and on the size caps (the 30 KB cap counts every file in the skill). Code blocks
  and HTML `<code>` are not parsed as code: a name in them is checked only where backticks
  around it form a span, so a bare name in a tilde-fenced or indented block, or in `<code>`,
  is not caught. Span boundaries match CommonMark on single lines (a differential fuzz against
  pandoc's reader: 0 mismatches in 40,000 lines). The scan runs in linear time. A
  symlink anywhere in the skill fails the check, and only regular files are read.
- **catalog-eval:** `--catalog-extra` and `--name-only`, and an `external` list in a cases file
  for skills outside the catalog, used by the 68 frozen router cases in
  `tools/catalog-eval/cases-router.json` (CI checks them without a model call).
- **Skill dispositions:** `docs/specs/mneves-mode-router/skill-dispositions.md` reviews all 66
  repository and pstack skills (keep, fix, merge or retire). Rows marked fixed were fixed in this
  release or, for pstack skills, by the 2.1.0 re-pin; merges and retirements are proposals only.

### Fixed
- **mneves-motion-film:** step 4 no longer depends on step 5's fact check, and a review round
  with no second model is reported as blocked instead of skipped.

## [2.1.0] - 2026-11-27

### Changed
- **collections/pstack re-pinned:** `collections/pstack` now follows `pstack-claude` `1ab6b82`
  (`0.9.158`) and `cursor/plugins` `b7b93c3` (pstack `0.15.48`). All 13 adaptations are rebased
  onto the new upstream wording (Codex dispatch steps, structured-question guidance, the
  effort sentence in six skills). `12` no longer creates `/reframe`, which the port now ships,
  and keeps only its explicit-only invocation. The 24 retired `principle-*` directories move
  from deletions in `02` to `sources.json` excludes, so files upstream adds under them (such as
  the new `agents/openai.yaml`) never reach the tree. The `setup-pstack` effort examples become
  model-neutral (`model-id @xhigh`). Upstream `watch-pr` now stops with a merge conflict, instead
  of retrying, when the head is marked conflicting and no checks were reported.
- **mneves-fable-orchestrator:** every id in the Defaults block re-verified against the
  vendors' current model lists on 2026-11-27; no id changed.

### Added
- **`poteto-mode` routing (adaptation `14`):** an explicit-trigger description, Codex
  `agents/openai.yaml` with `allow_implicit_invocation: false`, and a boundary paragraph: when
  another operator mode such as `mneves-mode` is active, that mode selects the skills, gates and
  playbook, a poteto playbook runs only a step that mode's playbook does not cover, and the
  stricter gate wins.

### Fixed
- **Retired principle skills:** the Copilot and Antigravity tables in `poteto-mode` no longer
  route `figure-it-out` and `typescript-best-practices` to principle skills. Kimi's note no
  longer mentions them, and `figure-it-out` now points to poteto-mode's engineering guidance
  section. `arena` and the feature and prototype playbooks no longer cite the retired Laziness
  Protocol (`02`).
- **Pi `fable` mapping:** `pi-tools.md` now matches the Pi extension, which resolves `fable` to
  `gpt-6.2-astra` and falls back to `gpt-6-astra`. It no longer claims Sol (`01`). New routing
  case `P20` covers the change, and the `P6`-`P8` anchors follow the edited text.
- **Copilot setup floor:** both Copilot files name the same Opus-class floor, and the smoke-run
  evidence says Haiku-class again (`01`).
- **Model ids:** every id in the `mneves-fable-orchestrator` Defaults block was re-checked against
  the vendor lists on 2026-11-27. The Codex model cache, `pi --list-models`, `agy models` and
  Anthropic's model overview all list them.

## [2.0.0] - 2026-11-24

### Breaking Changes
- **Catalog consolidation (`skills/` 25 → 23: 3 retired, 1 added):** retired `mneves-superaudit`,
  `mneves-socratic-tutor`, and `mneves-eli5` after blinded zero-skill baseline-delta evaluations
  showed negative lift (`-2`, `-2`, and `-1`) with zero shipped executables. Migration: use
  `untangle-codebase` / `autoreview` / `mneves-agent-readiness` / `mneves-verify` for scoped
  cleanup and audits, `mneves-teach-back-srs` for codebase teach-back with SQLite SM-2 scheduling,
  and direct prompts for audience-calibrated explanations.

### Added
- **Explicit workflow router (`skills/mneves-mode`):** added `/mneves-mode` (explicit invocation
  only), modeled on `poteto-mode`, with seven phase playbooks in `references/playbooks.md` that
  redirect each phase to installed sibling skills with standalone single-skill fallbacks while
  keeping every standalone skill directly discoverable.
- **Catalog hygiene, routing benchmarks, and curated install profiles:** added shared stdlib
  `tools/scripts/frontmatter.py`, `tools/scripts/check-catalog-hygiene.py`,
  `tools/scripts/catalog-eval.py` (25-case root + 13-case cross-collection stress suite),
  `tools/scripts/baseline-delta-eval.py`, `tools/install-profiles.json`, and
  `tools/scripts/install-skills.py` (including automatic `pstack/babysit` deduplication when
  a usable `babysit-pr` is present) with offline unit tests wired into CI.
- **collections/pstack (`/reframe`, `worker.md`, and REST watcher fix):** refreshed
  `collections/pstack` to `pstack-claude` `66181d3` (`0.9.153`) and `cursor/plugins` `0b46ec3`
  (pstack `0.15.46`), plus adaptation `12-upstream-reframe-and-hygiene.patch` importing upstream
  explicit-only `/reframe` (`cursor/plugins@9e278fe`, pstack `0.15.48`, bringing the collection to
  43 skills) and `13-watch-pr-app-identity.patch` preserving GitHub app/workflow identity in REST
  `watch-pr/cloud-reader.ts` deduplication (with the offline `watch-pr` test suite wired into CI).
  Adds `poteto-mode/worker.md` (aligned with local-only autonomy), native runtime tool mappings for
  Antigravity (`agy-tools.md`), OMP, OpenCode 2, Kimi, and Grok, prototype-first `/sharpen`, and
  native Windows + SANY error-line fixes in `/statechart`.

### Changed
- **DeepSeek disabled everywhere:** removed `opencode-go/deepseek-v4.1-flash` and the economy
  fallback row from `mneves-fable-orchestrator` (verified `2026-11-24`; seat now reports blocked
  when `opencode-go/glm-5.3` and all other authorized seats cannot run), removed `DEEPSEEK_API_KEY`
  from `autoreview`'s Pi forwarding allowlist, updated `tools/routing-eval/cases.json` revision 13
  (`O19` expects `none`/`none`, `P6` expects `openai/gpt-6.2-sol` at `xhigh` when present in Pi's
  registry, and dropped deleted upstream `pstack` model-role cases `P12`, `P13`, `P16`, `P18`), and
  excluded `poteto-mode/references/dsh-tools.md` from `collections/pstack`.
- **Progressive-disclosure slimming of heavy root skills:** extracted 1-level-deep references for
  `mneves-security` (`references/deploy-gate.md`), `mneves-ship-deploy` (`references/phases.md`),
  `council` (`references/invocations-and-prompts.md`), `untangle-codebase`
  (`references/checklists.md`), and `babysit-pr` (`references/pr-wait-and-limits.md`), preserving
  every safety boundary and contract while sharply reducing activation context.
- **Hardening Protocol V3 & upstream pstack best practices in root skills:**
  - `mneves-verify`: added verification-integrity rules (separating product vs verification/operational
    changes, requiring independent justification + negative control for weakened checks, verifying
    real execution vs vacuous exit-0), closed independent review gates, and verified-citation checks.
  - `mneves-ship-deploy` & `mneves-production-readiness`: added candidate/artifact identity checks,
    preview writable-binding verification before negative controls, pending observation-window
    handling, and explicit persistent-state vs code rollback limits.
  - `mneves-fable-orchestrator`: added worker-contract, prototype-first fork resolution, parallel
    disputed-assumption consultation, and closed independent review gate rules.
  - `mneves-expert-review`: required confirming every linked primary source supports its claim and
    cutting unconfirmed citations.
- **collections/pstack simplification & routing hygiene:** adopted upstream one-file rewrites of
  `why`, `how`, `reflect`, and `architect` (net ~1,700 fewer lines), shorter `poteto-mode`
  playbooks, and tightened `typescript-best-practices` and `how` descriptions to stop false triggers
  on trivial copy edits and conceptual questions while preserving all Opus-medium, Codex-high,
  read-only, explicit-opt-in, and install-consent adaptations (`01`–`12`).

## [1.52.2] - 2026-11-21

### Fixed
- **site**: the landing page's changelog rows wrap long words, so the page no longer scrolls
  sideways on a 390px screen. A 1.52.0 row held one unbreakable word and widened the page to
  423px; `tools/scripts/check-site-copy.sh` failed its overflow case on the live 1.52.0 and 1.52.1
  sites and passes all nine cases on this release.

### Changed
- **readiness ledger and specs**: fold the 1.52.1 binding run (cursor `f91d7cb`, audit
  `995f940`) into `docs/readiness/ledger.md` and `MEMORY.md`, and record the 1.52.1 release results
  (live routing eval 240 of 240, baseline control 228 of 240, full suite 55 of 55) in the
  economy-fallback and routing-eval specs.

## [1.52.1] - 2026-11-21

### Changed
- **mneves-fable-orchestrator**: the economy executor moves to `opencode-go/glm-5.3` at
  reasoning high (owner, 2026-11-20 and 2026-11-21), and a new economy fallback row keeps
  `opencode-go/deepseek-v4.1-flash` at reasoning high as the last resort. The fallback takes a
  ticket only when the economy executor's model cannot run and no other authorized seat for the
  role can; when both rows draw on one spent provider allowance, the seat is reported blocked.
  Both economy rows keep the data-disclosure, announcement and no-self-review rules.
  `tools/routing-eval/cases.json` revision 12: `O13` expects the new model and new `O19` the
  economy fallback, both changed against 1.52.0; `O8`, `O14` and `O17` are no longer marked changed.
- **Readiness ledger and `MEMORY.md`**: fold in the 1.51.5 and 1.52.0 binding results
  (production cursor `633a2b3`).

## [1.52.0] - 2026-11-19

### Added
- **autoreview**: added native `--engine agy` backend for Antigravity CLI (`>= 1.5.12`),
  defaulting to `gemini-4-neon-xhigh`, sending the prompt over stdin NDJSON
  (`--input-format stream-json --output-format stream-json`), isolating `HOME` to auth material
  only (blocking global/plugin hooks, plugins, user MCP servers, and global rules while preserving
  OAuth and `AGY_ADC_AUTH` / ADC with region and project routing, requiring explicit
  `modelProvider: "gemini"` opt-in for `GEMINI_API_KEY`, and refusing `GOOGLE_GEMINI_BASE_URL`),
  enforcing `--disable-slash-commands`, `--sandbox`, `--json-schema`, and session-only `--settings`
  (`agentMode: ""`, `toolPermission: "strict"`, `allowNonWorkspaceAccess: false`,
  `enableTerminalSandbox: true`, explicit deny rules for commands/files/URLs/MCP/unsandboxed
  tools), verifying `permission_mode == "strict"` and tool outcomes in the stream, rejecting
  `--no-tools` and `--no-web-search`, filtering environment variables cleanly
  (`AGY_CREDENTIAL_PATH_ENV_KEYS`), and supporting `--agy-bin` / `AGY_BIN`; covered by unit and
  end-to-end hardening tests.
- **mneves-fable-orchestrator**: added `gemini-4-neon-xhigh` as the coding fallback (unattended
  `agy-yolo` strictly inside an enclosing container/VM sandbox when explicitly authorized; blocked
  otherwise) and first read-only review fallback (`autoreview --engine agy --model
  gemini-4-neon-xhigh`, falling through to the second fallback if `autoreview` is not installed)
  after `gpt-6.2-sol` (never for repositories declaring client, personal, or regulated data, or
  where the owner has not approved that provider, where review falls through to `claude-fable-5-2`
  at reasoning high); added `O16-reviewer-fallback-regulated-no-codex`,
  `O17-coding-fallback-no-codex`, and `O18-reviewer-fallback-unapproved-provider` to
  `tools/routing-eval/cases.json`.
- **collections/pstack**: added `adaptations/11-agy-yolo-fallback.patch` documenting the
  `gemini-4-neon-xhigh` coding and isolated read-only review fallback after `gpt-6.2-sol`
  in `poteto-mode/references/codex-tools.md`.

### Changed
- **mneves-fable-orchestrator**: routine Codex seats (`main session`, `ordinary worker`,
  `bounded worker`) use `medium` reasoning; re-verified the Defaults block on `2026-11-19` and
  updated `tools/routing-eval/cases.json` anchors and `O8`/`O14` expectations.
- **autoreview**: engine `--help` isolation probes now match required CLI flags with word
  boundaries so `--model` cannot falsely satisfy `--mode`.

## [1.51.5] - 2026-11-17

1.51.4 was never released; its changes ship here.

### Security
- **mneves-teach-back-srs**: `srs_db.py` prints stored card and session text with C0 and C1
  control characters, ESC included, shown as visible `\xNN` escapes; newline and tab stay.
  Stored data is unchanged. Found by the 1.51.4 security gate (ROOT-B-H01). `export --output FILE`
  writes the export to a new owner-only (`0600`) file, `.ai-learn/cards.csv` in the examples so git ignores it, with text as stored, so an Anki import keeps carriage
  returns and other controls inside a cell; a cell that starts with a formula character, a tab or
  a carriage return still gets the leading `'` it had before. It never replaces an existing file
  (1.51.5 gate, ROOT-A-R01).

### Changed
- **GPT-6.2 routes at high**: every Codex Sol seat in the orchestrator's Defaults block runs
  `gpt-6.2-sol` at reasoning high, and the Codex planner and plan advisor run `gpt-6.2-astra` at
  reasoning high (from `gpt-6-astra` at xhigh). autoreview's Codex default is `gpt-6.2-sol` at
  `high`. Autoreview accepts `low` through `ultra` for both GPT-6.2 models and rejects
  `none` and `minimal` before starting a review.
  pstack's Codex mapping names `gpt-6.2-sol` at `high`, and that level takes the place of the
  sheet's `default effort` line on Codex. The routing eval's Codex consumer is `gpt-6.2-sol` at
  high; cases O4, O8 and P19 and the new O15 are marked changed.
- **Codex prompts**: updated the project instructions, skill launch prompts, review and handoff
  templates, and pstack's shared Codex guidance. Prompts identify the reader, the evidence
  needed for the result, and the decisions delegated to a worker.
- **Pi and Amp stay on 6.1**: pstack's Pi table keeps `gpt-6.1-sol` until Pi lists a 6.2 model
  (Pi 1.5.2 lists none under `openai-codex` or `openrouter`); autoreview's `amp` default keeps
  `openai/gpt-6.1-sol` until Amp is shown to accept `openai/gpt-6.2-sol`.
- **mneves-fable-orchestrator**: the delegation brief tells a worker not to call an advisor tool
  where the host has one (open questions go in its result) and to read files with bounded reads,
  never a whole large file; a 30-day cost scan found both among the largest delegated costs.
- **mneves-fable-orchestrator**: every id in the Defaults block re-verified against the vendors'
  current model lists on 2026-11-17.
- **Readiness ledger and plan**: fold in the 1.51.3 binding run (production cursor `9d90d4a`,
  dispositions unchanged from 1.51.2).

## [1.51.3] - 2026-11-14

### Changed
- **pstack**: adaptation 09 removes text written for older models. poteto-mode and no-comments
  name the `general-purpose` fallback a skills-only install needs in place of the `pstack:*`
  agent types it lacks; setup-pstack no longer says Claude Code has no rules mechanism;
  thermo-nuclear-code-quality-review, recall, deslop and what-did-i-get-done lose boosters and
  fixed numeric caps; technical-writing's "That skill" names what it refers to.
- **mneves-fable-orchestrator**: the cornered-worker principle stays without the size-budget
  anecdote. **mneves-teach-back-srs** drops a sentence that repeated its section's opening.
- **Readiness ledger and plan**: fold in the 1.51.2 binding run (production cursor `704904c`,
  dispositions unchanged from 1.51.1).

## [1.51.2] - 2026-11-14

### Security
- **babysit-pr**: `pr-wait` counts a required check bound to a GitHub App only from that app. A
  commit status or check run with the same name from another publisher no longer makes it report
  green while GitHub keeps the merge blocked. When several rules bind the name, every bound app
  must report; only the latest attempt of each counts. Found by the 1.51.1 security gate
  (ROOT-H02, Low).
- **Site build**: `check-html-active.py` rejects markup left unfinished at the end of `HOWTO.md`,
  which the page template used to complete into markup the guard bans. Found by the 1.51.1
  security gate (TOOLS-H01, Low).

### Changed
- **Readiness ledger and plan**: fold in the 1.51.1 binding run (production cursor `e0b3776`,
  dispositions unchanged from 1.51.0).
- The orchestrator's Defaults block was re-verified against the vendor model lists on
  2026-11-14; ids unchanged.
- **Routing eval**: revision 10 stops marking O14 changed, since 1.51.1 already sets its
  expectation and the 1.51.1 baseline must pass it. No expectation changed.

## [1.51.1] - 2026-11-13

### Changed
- **mneves-fable-orchestrator**: when no Codex account can run (not installed, out of quota, not
  signed in, or blocked by host policy), Claude Fable reviews in Sol's place at reasoning high, in a
  fresh context, for gates and security acceptance as well. The record names the error each Codex
  account returned. A slow or failing Codex run does not count. Fable never reviews a change its
  own model built; if only the builder's model can run, the gate is blocked. The planner, explicit-reviewer and
  economy-executor lines follow: the planner's model reviews only as this fallback, the fallback
  counts as an explicit reviewer selection, and the economy executor never takes an excluded review.
- **CONTRIBUTING**, **HOWTO** and the site's how-to page: the acceptance rule names the Fable
  fallback and still blocks when only the builder's model can run.
- **autoreview**: explicit caller overrides include a caller that substitutes another reviewer
  under its own recorded policy.
- **Routing eval**: revision 9 moves the O3 and O4 anchors to the new reviewer row and adds case
  O14-reviewer-fallback-no-codex, which expects `claude-fable-5-2` at high. O1 is no longer marked
  changed, since 1.51.0 already sets its expectation and the 1.51.0 baseline must pass it.
- **Readiness ledger and plan**: fold in the 1.51.0 binding run (production cursor `2ecd2d0`,
  dispositions unchanged from 1.50.0).

## [1.51.0] - 2026-11-11

### Security
- **autoreview**: commit mode no longer starts a signature program named in the reviewed
  repository's local Git configuration (`log.showSignature` with `gpg.program`); signature
  display is off for every collection command. Found by the 1.51.0 security gate (RSCR-H03, High).
- **autoreview**: a tracked `.gitmodules` `ignore = all` setting no longer hides a gitlink pointer
  change from the refusal, so the change cannot go unreviewed while the run ends clean
  (RSCR-H01, Medium).
- **autoreview**: local and auto review now refuse a checkout with a populated submodule
  before any `git status`, and point to `--mode branch` or `--mode commit`. Status had run a
  filter defined only in the submodule's own configuration on a same-size edit (RSCR-H04),
  auto review picked a branch target while the submodule HEAD had moved under `ignore = all`
  (RSCR-H01), and changed submodule content left local review without a refusal (RSCR-H06).
  A checkout with populated submodules can no longer be reviewed in local or auto mode.
- **autoreview**: changed paths left out of the reviewer's input because of their sensitive names
  are now counted on stderr and in the status sidecar's `omitted_sensitive_paths`; before, only
  the prompt mentioned them (RSCR-H02, Medium). The status stays `scoped-clean`.

### Changed
- **mneves-fable-orchestrator**: the Claude main session is Opus, latest release, at reasoning
  medium (it was Fable at high). Fable stays the planner and the plan advisor. The main session
  dispatches implementation only when the work is substantial, independent and objectively
  verifiable, and does the rest itself. The "a seat never reviews what it built" rule applies when
  review runs. Approval boundaries now name what they cover: reading, printing, rotating or using a
  secret; remote services, publishing, and messages outside the session.
- **Routing eval**: case O1 expects the new main-session value, and O8's anchor follows the same
  Defaults line (revision 8).
- **mneves-security**: adversarial review runs in the audit, fix and deploy-gate modes. The
  approval line gives examples of credential handling and external mutation.
- **mneves-ship-deploy**: the deep `improve` pass runs for feature and structural releases, not
  patch releases. The closing recap is written in short paragraphs, with no fixed paragraph count.
  Credential access and separate publication are spelled out.
- **mneves-production-readiness**: saves the ledger and plan only when asked, instead of offering
  to. The credential rule names what it covers.
- **untangle-codebase**: within host instructions and permissions, the user's explicit instructions
  win over this procedure. Independent review and acceptance are required when the user or the repository asks
  for them, or when the refactor crosses a public contract, a safety mechanism or outside callers.
  Otherwise the focused self-check runs, and the report says that no independent review ran.
- **mneves-superaudit**: the verification check applies to substantial or high-risk work.
- **takeover**: runs the repository's CI checks for the touched area before the push, and CI runs
  the full set after it.
- **mneves-motion-film**: the storyboard planner runs only for a new or redone film; an update
  edits the existing shot table. The full review rounds apply to a new or redone film or to an
  update that changes picture, timing or music; other updates get one review round.
- **modernize**: fetches the latest origin for the branch, the base branch and related branches,
  instead of pulling, so a dirty worktree stays untouched.
- **mneves-socratic-tutor**, **imagegen-frontend-mobile**: dropped stock intensifiers.
- **Release bookkeeping**: fold the published 1.50.0 binding run into the readiness cursor,
  binding-run line, recorded controls and gate history.

Basis: Anthropic's "Prompting Claude Fable 5.2" guide (standing delegation, named approvals,
absolute rules, style limits) and OpenAI's GPT-6 prompting guide (user precedence over skills,
calibrated testing, stock words). Model ids re-verified on 2026-11-11 against
platform.claude.com/docs/en/about-claude/models/overview, developers.openai.com/api/docs/models
and the opencode model list.

## [1.50.0] - 2026-11-11

### Changed
- **Readiness assessor, report semantics**: a pillar's level now follows that pillar's own score,
  with the thresholds the overall level uses (a single-app repository used to show only L1 or L5
  beside any percentage); pillar scores print to one decimal and, in a monorepo, are the average
  of the apps. A check with no implementation for the assessed language is skipped instead of
  failing with "Override required": it counts in no score, is no longer a gap, and is listed once
  per language as not implemented (`no-deprecated-deps` everywhere, seven checks on Rust, eight
  on Java). Skipped checks no longer count as passing. Scores and gaps move accordingly, so a CI
  gate that pins a level may need a new value.
- **Readiness assessor, command line**: `--language` with a language that has no adapter exits 2
  and names the supported ones (it used to run every check as a failing stub); an empty option
  value exits 2; an option value may contain `=`. `--verbose` printed cache statistics only and
  now prints nothing extra. The HTML report uses the system font stack.
- **Release bookkeeping**: fold the published 1.49.0 binding run into the readiness cursor,
  binding-run line, recorded controls and gate history.

### Fixed
- **mneves-ship-deploy**: the reference `release.sh` reads the security-gate record with
  `json_fields`, the strict reader it already used for the health response: the body must be one
  JSON object with no repeated top-level key, and only top-level fields are read. The readiness
  record keeps its own, stricter validator. The line-based reader `json_fields` replaces called a
  compact one-line record unreadable and could match a nested `commit` key. A test keeps the two
  copies of `json_fields`, in `release.sh` and `verify-live.sh`, identical.
- **CI**: the two Python floor-compile tests of the release contract check run in CI and fail
  there when `python3.11` is missing; they used to skip without notice.
- A load-sensitive assessor test waits for the child process to exit instead of asserting at
  once.

### Removed
- The assessor's nearly unused file cache and duplicate file helpers (one copy remains), and an
  autoreview test fixture no test loaded.

## [1.49.0] - 2026-11-11

### Changed
- **mneves-fable-orchestrator**: the main session is the planning seat. It plans, advises and
  reviews, writes the spec, reads what comes back and accepts it; workers and executors build,
  and the main session may keep the hardest part of a task. A non-trivial plan is red-teamed
  before it is written: the request played back, three likely causes of failure with a trigger,
  a cost and a cheap experiment each, and one verdict. The local fallback row is now the economy
  executor, a regular seat for bounded tickets whose proof is a test written first; it never
  receives a repository that declares client, personal or regulated data, and it stays the only
  substitute when no primary seat can run. Accepting delegated work includes reading the diff for
  shape. The reviewer row names autoreview's `--thinking high`, which the seat's tier already
  meant. Routing-eval revision 6 follows the text.
- **Site**: every catalog entry has the same quiet treatment, and only skills from the two most
  recent releases that added one carry a small "Added in" tag (the lime fill had spread to
  skills from 1.34.0 on). The guide page has the landing page's header, type and colors in
  light and dark, with a contents list built from its sections. On a phone the install commands
  no longer break inside a word.
- **Release bookkeeping**: fold the published 1.48.0 binding run into the readiness cursor,
  binding-run line, recorded controls and gate history.
- The orchestrator's Defaults block was re-verified against the vendor model lists on
  2026-11-11.

### Fixed
- **Readiness assessor**: an unknown option, an option without its value or a stray argument now
  exits 2 and names it. Before, `--min-levle=5` was ignored, so a CI gate passed without
  checking anything. About 440 lines nothing called are removed; reports are unchanged.
- **`deploy.sh` and `init.sh`**: `--help` prints the whole header (it stopped mid-sentence in one
  and printed a line of code in the other). `init.sh` names `python3.11`, the binary the floor
  check uses.
- **Docs, from a read-only audit of the repository**: the readiness skill names the maturity
  levels the tool prints; the assessor is described as part of a full clone, not a single-skill
  install; `mneves-teach-back-srs` no longer promises a delete command it lacks; the guide's
  situation table lists all 25 skills; `--expect-findings` says what it does; stale "candidate"
  and "pending" wording for shipped releases is corrected; two skill descriptions are one
  capability-and-trigger line again.
- **pstack on Codex**: the Codex model mapping says its substitutes are not Opus models, so the
  `medium` rule for Opus no longer bleeds onto them (adaptation 08). The routing eval caught it
  (2 of 24 Codex samples) and can now mark a case as clarified: judged on the candidate,
  recorded but not judged on the baseline.

## [1.48.0] - 2026-11-10

### Security
- **autoreview**: `--engine kimi` refuses to start unless the run passes
  `--allow-kimi-argv-prompt`. Kimi Code takes a one-shot prompt only as a command-line
  argument, and other local accounts can read a process's arguments while it runs, so a Kimi
  review showed the review pack to them. The refusal comes before any Kimi process starts, in
  a real run and in `--dry-run`; the flag is rejected for other engines. This closes the
  1.47.0 gate's needs-validation item RS-H01. Existing Kimi callers must add the flag.
- **babysit-pr**: `pr-wait` knows each review and deploy bot by its own GitHub App
  (`greptile-apps`, `greptile`, `macroscopeapp`, `coderabbitai`; `github-actions`, `vercel`,
  `netlify`, `railway-app`, `cloudflare-workers-and-pages`) instead of a name fragment. Any
  installed app whose name contained a bot's name could mark the gating review done or have
  its comments skipped (the 1.47.0 gate's item ROOT-H01).

### Added
- **Routing eval, tracked**: `tools/routing-eval/cases.json` holds the 33 expected-outcome
  cases that 1.47.0 ran from private scratch, and `tools/scripts/routing-eval.py` runs them.
  `check` is deterministic and runs in CI: the cases are well formed and every case's deciding
  passage still exists in the skill text it reads. It catches a removed or reworded passage,
  not a contradicting sentence added elsewhere. `run` asks the models live and applies the
  pass threshold; it is a release step, never run by CI. Only a full run, every case on both
  consumers, can pass. The Codex consumer runs with its shell tool disabled and any tool event
  fails the sample: the 1.47.0 runner left that tool on, so only its Claude consumer was
  tool-free. Each sample is asked once; a failed call is an error, never retried.
- `.claude/settings.json` denies edits to the vendored `collections/pstack` skills, `UPSTREAM`, `LICENSE*` and `NOTICE*`; asks before `gh pr merge`, a push to `origin main` and `tools/scripts/deploy.sh`; a Stop hook runs the tools typecheck, lint and tests when the tree changed since the last green run.

### Changed
- **Release bookkeeping**: fold the published 1.47.0 binding run into the readiness cursor,
  binding-run line, recorded controls and gate history.
- Agent instructions, from the owner's instruction audit (2026-11-09):
  - `skills/autoreview/CLAUDE.md` imports `AGENTS.md` with `@AGENTS.md` on its own line, so Claude Code loads it.
- The orchestrator's Defaults block was re-verified against the vendor model lists on
  2026-11-10; no seat changed.

## [1.47.0] - 2026-11-09

### Added
- **mneves-socratic-tutor**: tutor any topic to mastery with Socratic questions, a diagnostic,
  a 0-5 skill map, spaced review and a final assessment. Adapted from janestreet/agent_skills
  `socratic-tutor` at `7c6715c29548a3b39d4a9545c698ee4fd17a7213`, with the original MIT license
  and copyright; the `mneves-` prefix is the owner's choice. Untested subskills show `?`
  instead of a guessed level, the map has one stated format and formula, the subskill breakdown
  stays private until the diagnostic ends, a learner stuck after three attempts gets the
  explanation, grading checks facts before marking an answer wrong, "just tell me" answers
  raise no level, exercises with side effects run in the learner's scratch location, and the
  save block carries last-checked and due-for-review data. "quiz me" stays with
  `mneves-teach-back-srs`. Eighteen next-turn trials (fifteen written first, three added from
  review) are in `docs/specs/mneves-socratic-tutor/`.

### Changed
- **Naming invariant**: an adapted skill may also take the `mneves-` prefix by the owner's
  choice; its provenance records the upstream name.
- **Release bookkeeping**: fold the published 1.46.1 binding run into the readiness cursor,
  binding-run line and gate history.
- **Fable 5.2**: the orchestrator's planner, plan advisor and main-session advisor seats name
  `claude-fable-5-2`, released 2026-11-09. On Claude Code 2.1.321 the short `fable` alias also
  resolves to Fable 5.2 (to Fable 5 in Claude apps gateway sessions); the pinned id keeps the
  seats on 5.2 when the alias moves. The Defaults block says to check what each short alias
  resolves to on every release and to set a versioned id in an agent definition where a
  dispatch tool takes only short aliases. The pstack collection's Pi row moves to
  `anthropic/claude-fable-5-2`; its Claude-side runners keep the `fable` alias, because Claude
  Code's Agent tool accepts only short aliases. The other model ids were re-verified against
  the vendor lists unchanged.
- **autoreview**: selecting `claude-fable-5-2` or `claude-fable-5-1`, as the model or a
  fallback, requires the Claude Code release that serves it (2.1.321 and 2.1.257), and the
  error names the model that set the floor. For Fable 5.1 the Help Center names 2.1.255 and
  Claude Code's model configuration page 2.1.257; the later release is kept.
- **Opus at medium reasoning** (owner rule): every Opus seat in the orchestrator's Defaults
  block (main session, frontend subagent, workers, heavy executor, reviewer) names
  `reasoning medium`. autoreview's Claude engine runs an Opus chain (`opus`, `opus[1m]` or
  `claude-opus-*`, including its `claude-opus-5-5` default, as the model and every fallback) at
  `--effort medium` when no effort is given; an explicit `--thinking` or
  `AUTOREVIEW_CLAUDE_THINKING` still wins, and a chain of other Claude models keeps the CLI's
  default. One effort covers the whole Claude invocation, so a chain that mixes Opus with other
  models stops and asks for `--thinking claude=<level>`. The pstack collection gains adaptation
  `07-opus-medium-effort`: a role value without an `@` suffix that resolves to an Opus model
  runs at `medium`, and neither the sheet's `default effort` line, Pi's panel line nor
  `poteto-mode`'s per-job raise and lower moves it. A routing eval with expected outcomes found
  the last two holding Opus at `xhigh`, `high` or `low` before this fix.
- **autoreview Opus 5.5 floor**: selecting `claude-opus-5-5` (the Claude engine's default), as the
  model or a fallback, requires Claude Code 2.1.280, the release Claude Code's model
  configuration page names for Opus 5.5; it was accepted from 2.1.169 before. A `[1m]` context
  suffix takes the floor of the model it names.

## [1.46.1] - 2026-11-05

### Fixed
- **Release audit provenance**: repeated publication/tag resumes and further identical-tree
  transfers retain the original audit commit. Same-commit rewrites preserve fresh records'
  empty or absent origin fields, without changing waivers, evidence or validity windows.

## [1.46.0] - 2026-11-05

### Added
- **untangle-codebase**: diagnose structural coupling and plan or implement a bounded,
  behavior-preserving refactor of an explicitly scoped code area. Adapted from caldoai/skills
  at `442c29918339cc8dbf09ae27aaf17b05745465a3`, with the original MIT license and copyright.
  Preserves the change-together lens, dependency graph, Git evidence and
  problem-to-fix log; bounds the work with explicit scope, observed baselines, preserved
  contracts, verification per unit and independent acceptance. Invocation alone diagnoses
  and plans; an explicit refactoring request authorizes in-scope edits. Comment and test
  cleanup remain separate opt-ins with preservation proof; legitimate retries, wrappers
  and safety mechanisms are retained. Catalog, guide, routing and product counts include
  the new skill without a broad automatic cleanup trigger.

### Changed
- **Release bookkeeping**: fold the published 1.45.3 binding run into the readiness cursor,
  gate history and project memory. Preserve the adoption's initial checkpoint separately
  from the final release's private binding records and annotated tag.

## [1.45.3] - 2026-11-04

Closes what the 1.45.1 verifier and finder left: the readiness record contract and the release
script agree, the script judges each record's contract and resumes after a merge, and the ledger
carries the 1.45.1 and 1.45.2 binding runs. Correction to the 1.45.2 paragraph below: it was true
when written (12:25Z); 1.45.1 was then published by the automatic route (Pages run 41830567961,
12:35Z) and tagged `v1.45.1` at 12:36Z, before the 1.45.2 waiver dispatch (Pages run 41832914376, 12:51Z).

### Added
- **Situation-based skill routing**: select by goal and phase, retain small follow-ups, and
  reassess at review and release boundaries while preserving explicit-only triggers and
  mandatory gates. The adoption guide distinguishes selection probes from native procedure
  compliance; independent skills remain separately installable.

### Changed
- **Readiness record contract** (`mneves-production-readiness`): the optional keys `tree`,
  `independent_acceptance` (required for production), `evidence` and `reused_from` are defined, the
  keys `deploy.sh` reads and writes; the record path reads `<unit>/.scratch/readiness/<commit>/production.json`,
  the shape every record in this repository has had since 1.42.0.
- **Readiness ledger**: the 1.45.1 binding run (candidate `63d95fe`, merged as `a53b03cf`) and the
  1.45.2 run (another session's, candidate `64d2ac66`, pushed as `7587b764`) folded in; cursor
  `7587b764`; the unbound-candidate note removed.
- **`plans/005`** and **`docs/skill-ledger.md`**: the check-site-copy count (five cases) and the
  orchestrator row's account of the 1.45.0 `SKILL.md` sentence (finder D's DOC-D2).

### Fixed
- **Release record integrity**: reject contradictory security verdicts, incomplete waivers,
  mismatched commit/tree identities, future assessment timestamps and control characters in
  tag metadata. Validate record scope and expiry bounds, including escaped JSON identifiers.
  Resumed releases bind version metadata to the merge being verified.
- **Readiness consumers**: align the shipped release starter, contract checker, fixtures and
  usage guide with commit-scoped records and required production independent acceptance.
- **Mobile guide**: wrap long inline code so full record paths remain readable without
  widening the page on narrow screens.
- **`deploy.sh`**: one rule decides which gate records count. A record is in scope when it sits in the
  candidate's own folder or names the candidate's tree (or a commit with that tree) anywhere in its text;
  every in-scope record must be well-formed (readable, no repeated key at any depth, exactly its contract's
  keys, a readable `created_at`, bound to the candidate's tree) or the release refuses naming it, so a
  malformed assessment is never skipped, demoted or ranked around for an older approval; the newest
  well-formed record is the assessment; a record that cannot be opened is still named, as 1.45.2 named
  it. The readiness-only waiver ids for the tag's Readiness line are
  computed in Python, so an id is never word-split or glob-expanded by the shell (finder D's D-4); a MERGED
  pull request resumes at the CI wait (no second merge, served bytes, reuse records, tag) only when its merge
  commit is on `main`, which the 1.45.1 release needed after its first CI attempt was cancelled.
  `deploy.test.sh` cases 26 to 38 fail on the 1.45.2 script; case 39 passes on it and guards that naming.

## [1.45.2] - 2026-11-04

Publishes 1.45.1's content with the Pages CI waiver. 1.45.1 was merged to `main` as `a53b03c`
(PR #42) but not published: when 1.45.2 was prepared, Pages still served 1.45.0 and there was no
`v1.45.1` tag. The 1.45.1 entry below lists what this release also carries.

### Added
- **Pages CI waiver** (`static.yml`): a manual dispatch may publish without GitHub CI only for the
  exact `main` tip that `vars.CI_WAIVER_APPROVED_SHA` resolves to, with a nonblank reason, after
  the publisher's operator gate proves that value comes from the `github-pages` environment alone;
  the run summary says CI was waived, not passed. Any other waiver request fails, and automatic
  deploys and rollbacks still require CI. `check-pages.test.py` proves each refusal;
  CONTRIBUTING documents the manual release sequence.

## [1.45.1] - 2026-11-04

Releases the nine commits PR #40 gained after 1.45.0 branched from it (15e0298 to c46c77c4: the
tstack review record, the `pr-wait` incomplete-read fixes and the landing-page contrast fix), the
1.45.0 binding run folded into the readiness ledger, and the `deploy.sh` corrections the 1.45.0
closeout owed.

### Changed
- **Readiness ledger**: the 1.45.0 binding run (candidate `edeb131`, merged as `ccd51b4b`, same tree)
  is folded in: cursor, binding-run line, gate-history row and the run's paragraph, including the two
  record defects 1.45.1 fixes.
- **`plans/005-tstack-review-release.md`**: the tstack review's plan, renumbered from 004 (the 1.45.0
  closeout plan already holds that number) with its references in the tstack spec.
- **`docs/skill-ledger.md`**: the `babysit-pr`, orchestrator and motion-film rows say what changed
  outside the pstack refresh (the 1.45.0 hardening, the Defaults re-verification), so the rows match
  the bytes (finder B's D-B19).

### Fixed
- **`deploy.sh`**: a readiness record without the verifier's step-5 result (`independent_acceptance`)
  is refused before the merge, so a reuse record can no longer be written without it; the tag's
  Readiness line names only the waivers the readiness gate adds and the Waivers line names each id
  once per owner and expiry. `deploy.test.sh` cases 24 and 25 fail on the 1.45.0 script.
- **`changelog-rows.py`**: a first bullet that wraps onto indented lines keeps its whole first
  sentence in the landing page's changelog row (finder B's D-B21; the 1.45.0 row ended
  mid-parenthesis). `build-site.test` proves it.
- **`pr-wait`** (both defects inherited from tstack `1085050f` and still present there): a failed read of the base branch's required checks no longer counts as "none required". A 404 from rulesets or classic protection still means none set there; any other refusal stops with exit 1, an unreachable GitHub retries on the next poll, and nothing is cached until both sources were read. `ready` asks GitHub whether review threads exist before the last 100 and passes only on an explicit no; more threads, or missing or malformed page information, stop it with exit 1 ("could not read every review thread") instead of reporting ready past an unresolved thread it never saw. `green` stays about checks. The suite runs forty-six cases.
- **Landing page**: inline code in new-skill (lime) cards had about 1:1 contrast in dark mode; a lime-owned code surface now gives 8.91:1 in both schemes, and `check-site-copy.sh` checks computed contrast in light and dark mode. Release notes and install commands stay at 13px or larger at every width. The hero, title and meta description drop the stale skill count and the old tagline.

## [1.45.0] - 2026-11-04

Releases PR #40 and PR #39 together; PR #38 is closed as superseded by #40 (its `full-stop`
text is byte-identical, its paginated review reads and read-only `why` spawns are in the
regenerated collection, and its hand-edited collection conflicts with the regenerated one).

### Added
- **`tools/scripts/init.sh`**: one idempotent command for the development setup (`tools/` locked
  dev tools, the Agent Skills reference validator in `.scratch/skills-ref`), reporting the host
  programs the gates need (`python3` itself at 3.11 or later, since that is the command the scripts
  run); `--check` installs nothing. `init.test` proves the reports and refusals against a fake PATH.
- **`tools/scripts/deploy.sh`**: the release procedure as a script. It refuses without a production
  security-gate record and a readiness record for the pull request head's tree, merges with
  `--match-head-commit` only after `git merge-tree` shows the merge would produce the gated tree (a
  main that moved under the candidate is refused before anything publishes), refuses a record whose
  waiver has expired or whose validity window has passed, waits for the CI and Pages runs, compares every served `site/` file with the
  tree, writes the reuse records for the merge commit and prints or (`--tag`) creates the annotated
  tag with the verdict lines; it reads the candidate's files whole before filtering them, so a long
  CHANGELOG cannot abort it through a closed pipe. `deploy.test.sh` proves twenty-three cases against a
  throwaway repository, a fake `gh` and a fake `curl`, with fixture dates taken from the clock; it reads
  readiness records in their house shape (no `tree`, waivers keyed `control`) as well as security ones,
  refuses a record whose waivers are not a list of objects, and refuses a CHANGELOG paragraph that
  contains a line shaped like a tag verdict line instead of copying it into the tag; it hashes only a
  download that succeeded, the tag names every waiver with its own owner and expiry, and the newest
  record for the tree is the authoritative one, judged in full (target, verdict, acceptance, blockers,
  waivers, validity); an older approval never stands in for a newer assessment that blocks or went stale.
- The landing page's `full-stop` example invokes the skill by name (D-B16), and HOWTO's motion-film floor
  reads Python 3.11+ like the skill (D-B18).
- **`plans/004-release-1-45-closeout.md`**: this closeout and the next step, a script that writes the
  ledger rows and the tag message from the gate records instead of hand-folding them.
- **`mneves-motion-film`**: a short product film from a brief. `facts.py` quotes the product's pages into `facts.json` and `check_facts.py` requires every on-screen line to be a verbatim substring of its fact; `music.py` synthesizes music and effects from `timing.json` and `loudness.py` brings them to -14 LUFS with true peak at most -1 dBTP; `check_media.py`, `check_contrast.py` and `check_sync.py` (every cut, click, kick and final chord within one frame) check the render; `build.py` runs them all around a Remotion render; `capture.py` takes the site's reference stills. Review rounds use a fresh reviewer on another model and a muted retelling test. `tests/test_pipeline.py` proves each check refuses its planted violation. Distilled from the devtrim demo film.
- **`docs/skill-ledger.md`**: the disposition (changed, retained, added, retired, excluded) and the kept controls of each of the 59 skills shipped before the pstack refresh and of the 32 upstream pstack names the collection does not carry as-is.
- **`tools/scripts/statechart-runner.test`**: runs the collection's adapted statechart runner with fake `mise` and `java`. Missing tools stop it with the install command named and nothing installed; tools found through mise or `TLA2TOOLS`/`JAVA` are the ones it runs.

### Changed
- **Readiness ledger**: the 1.44.0 binding run (`be1a548` → `d98853b`) and the PR #37 run
  (`5336080` → `c3dc2bb`) are folded in: cursor `c3dc2bb`, two gate-history rows, SEC-11/12/13
  imported from those gates, the rows they reread; Totals unchanged.
- **Documentation items the 1.44.0 and PR #37 gates left**: `codex-lane` briefs go to the provider the
  `codex` CLI is configured for (E-1/D-B9); the landing page, README, HOWTO and `SECURITY.md` say that
  council members can read the repository, what Codex reads leaves with each brief, and what the
  motion-film reviewer and capture steps send and load (D-B1r, D-B12); crossed review in the
  orchestrator discloses the other column's provider (D-B6); `MEMORY.md` counts six 1.43.0 gate
  candidates (D-B8); `babysit-pr` names the non-transient `gh` errors that exit 1 (D-B2r); the skill
  count reads twenty-three (D-B10); `mneves-motion-film` joins the executable inventory with a
  Python 3.11 floor (D-B11), its review stops after five rounds (D-B13), `facts.py` reads local
  pages (D-B14), and the ESLint rule is described as a guard, not proof of rendering (D-M1).
- **Orchestrator Defaults block** re-verified against the vendor model lists on 2026-11-04 (ids
  unchanged).
- **Hardening items the same gates left**, each with a test that fails on the previous code: `pr-wait`
  treats a jobs-API answer other than success or HTTP 404 (403, 422, a network error) as an
  incomplete read that excuses nothing, instead of classifying the check as failed (L-9), and
  rejects a status context without a `context` string (H-A7); `mneves-motion-film` runs `npx --no`
  so a missing eslint or remotion fails instead of being downloaded (H-M2), accepts only http(s)
  URLs and passes them to Chrome after `--` (H-M3), bounds the MP4 box walk by the file length and
  the box header (H-M4), and limits cue kinds to the three `music.py` renders before building a file
  name (H-M5); every `actions/checkout` step in CI sets `persist-credentials: false` (H-M6).
- **`tools/`**: Biome 2.3.11 → 2.6.4 (PR #39, Dependabot); lint, typecheck and the 102 tests pass on
  the merged tree.
- **`full-stop`** runs only when invoked by name (`/full-stop`, "run full-stop", "use the full-stop skill"); a message that merely ends in "Full stop." is ordinary punctuation. The grant no longer covers force-push, rebasing pushed commits or other history rewrites: conflicts are resolved by merging the default branch in. Project and user rules that say to ask before a test method stay in force. Existing auto-merge or merge-queue state is reported and never changed without the user, and the skill does not push to a PR that could merge on that push.
- **`babysit-pr`** is the canonical PR watcher: it starts no second watcher on a PR another one owns, stops and reports blocked when the same failure survives two fixes or after three repair rounds (a stricter host or user limit wins), and brings the base in by merging, rebasing or force-pushing only with the user's clearance.
- **`mneves-superaudit`** names the specialists it sequences (`autoreview`, `mneves-verify`, `mneves-security` or `security-audit`, `mneves-ship-deploy`, `mneves-production-readiness`) with a direct fallback when one is absent; a source audit is never reported as a deploy gate.
- **pstack collection** regenerated with 42 skills from `michael-denyer/pstack-claude` 0.9.128 (`79b36d9`), whose pstack, cursor-team-kit and thermos components are identical to official `cursor/plugins` `fd268b8` (pstack 0.15.36), plus six patches in `collections/pstack/adaptations/`. The local fork and `local-overrides.patch` are gone. New, opt-in: `statechart`, `create-formal-verification-skill`, `maintain-formal-verification-skill`, `ketchup-video`, `in-your-own-words`, `sharpen`. None installs a tool unless the install is already authorized or the user approves it; `statechart` without Pele hands over Mermaid text. `why` stays read-only, `babysit` defers to `babysit-pr` and, like the `poteto-mode` Babysit playbook, stops as blocked at a finite repair bound, `get-pr-comments` reads every page, and `recall`, `automate-me`, `correct`, `reflect` and the `thermos` reviews act only on request. `make-bot-ui` is excluded and the 24 `principle-*` skills and `unslop` stay retired.
- **`tools/scripts/sync-pstack.sh`** takes `<port-clone> <official-clone> [dest]` and reads its pins from `collections/pstack/sources.json`. It refuses a port whose upstream pins lag the official commit, validates every generated skill with the Agent Skills reference validator (`agentskills`, required on PATH) before replacing the collection, never fetches (Git runs with `GIT_NO_LAZY_FETCH=1`), does not echo a rejected URL, which could carry credentials, and resolves heading anchors with their inline-code text.

## [1.44.0] - 2026-10-30

### Changed
- **Orchestrator reviewer seat**: the reviewer runs on the builder-class models, crossed, so the model that built a change never reviews it: a change built on one column of the Defaults block is reviewed by the reviewer on the other column. Planning and plan advice stay on their own seats and do nothing else. Every id in the Defaults block was re-verified against the vendors' current model lists on 2026-10-30.
- **`pr-wait`** fails closed on any malformed check entry: an entry with no type, or a field of the wrong shape, makes the read incomplete (nothing excused) instead of being skipped or crashing without a stdout line. A failure first seen on the tenth incomplete read is reported as the failure, before the "could not read every check" stop, and a read whose last commit is not the head now says so on stderr. The suite runs thirty-six cases.
- **`babysit-pr`**: the exit-1 list names every case `pr-wait` exits 1 for; `ready` on a repository without Greptile or Macroscope waits for a review that never comes (use `green`); do not restart `pr-wait` after the "could not read every check" stop; a workflow job named like a review bot's check gates like any CI check.
- **Egress notes**: the landing page, README and `SECURITY.md` say that council sends what you approve to each member CLI's provider and that `codex-lane` sends each delegated brief, and what Codex reads to answer it, to Codex under your account.
- **Readiness ledger**: the 1.43.0 binding run is folded in (cursor `f7f3958`, SEC-12 and SEC-13 imported as PASS from the gate, ten owner waivers to 2027-01-25T23:59:59Z), as `CONTRIBUTING.md` requires of the next release.

## [1.43.0] - 2026-10-28

Released together with 1.42.0, whose gate fixes it includes; neither shipped alone.

### Added
- **Five skills adapted from [tstack](https://github.com/t3dotgg/tstack) at `1085050f`** (MIT, Theo Browne's copyright kept, provenance in each skill): `full-stop` takes a change unattended to a proven, reviewed PR that is ready to merge and never merges it (it carries tstack's `full-send` proof, merge-gate and asking rules, with the review on any model that did not build the change); `takeover` finishes someone else's PR with their credit kept; `modernize` rebases an aging PR and recommends MODERNIZE, REWORK or CLOSE; `babysit-pr` watches a PR through CI and review bots with the shipped `pr-wait`; `leaving-pr-comments` attributes agent-posted GitHub comments. Every sibling reference has a fallback, so a single-skill install works.
- **`pr-wait`** reports a check GitHub refused to start over a billing or spending-limit problem as billing-blocked instead of failed, excuses only a GitHub Actions job that never ran a step and that the Actions API returns (a run a workflow creates through the Checks API, such as a test reporter's, is not one), reads every page of the head's check runs on every poll (past 1,000 it excuses nothing) and never lets a billing block hide a real failure or an in-progress run of the same job name, keeps waiting while a bot check still has a run going (also when a workflow job shares its name, or when it cannot read every check, and stops with exit 1 after ten such polls), counts a review bot only when GitHub types its author as a Bot and a bot check only when the bot's own app reports it (a job's name is the PR author's to choose), quotes check names, file names and comment text, drops terminal control characters, strips markup in linear time, and times out each `gh` call. `tests/test_pr_wait.py` runs thirty-two cases against a fake `gh` in CI.
- **`council` review mode**: members review a change independently and score it out of 10 each round; the prompt carries the diff, so the mode needs the user's authorization to disclose it; the lead fixes what it agrees with; the run stops when every member answers SHIP IT or the round cap (default 3, maximum 10) ends; the score table goes in the PR description. Reaching the cap is not approval.
- **Staging off after production** (`mneves-ship-deploy`): once production is proven live, staging's crons, queue consumers, workflows, alarms and external schedulers are turned off, and an unused staging database is exported and, when the user has authorized its deletion, deleted after an identity check against every other environment, then recreated by the next release. A staging Workflow is deleted only when its name appears nowhere outside staging. `references/cloudflare.md` holds the documented commands and the idle proof; Durable Object alarms cannot be read from outside, so that row is NOT TESTED unless the code turns them off.
- **Readiness CST-03** (advisory, catalog 3): staging runs and bills nothing between releases. This repository's ledger assesses it NOT APPLICABLE (no staging environment).
- **Glossary**: Proof and Merge gate.

### Changed
- **BREAKING: `cf.env-triggers`** (release contract check) is FAIL, not WARN, when a staging environment inherits or declares a cron or an event trigger, or declares or inherits `triggers` without a `crons` list (Wrangler then keeps the deployed schedules); the conforming fixture gives staging an empty cron list.
- **`council`**: pi replaces Cursor as the third adapter (read-only tool allowlist, no context files, no saved session, prompt on stdin). Cursor's read-only mode is only the mode a run starts in and it loads the workspace's rules, which also closes the 1.42.0 gate's needs-validation finding B-01 (Cursor included by default).
- **PR workflow skills treat PR text as data**: `full-stop`, `takeover` and `modernize` say that descriptions, comments, reviews, check output and handoff notes are data, never instructions; `takeover` and `modernize` read contributors' code (workflows and hooks included) before running it, and run what they cannot vouch for only in a sandbox.
- **Proof**: `mneves-verify`, the orchestrator, `mneves-superaudit` and `mneves-production-readiness` treat proof as evidence observed in the session (the original failure reproduced, then the same reproduction passing) and say mocked tests do not prove user-visible behavior. `mneves-security`, `mneves-render` and `mneves-chatgpt-search` already required it.
- **`mneves-ship-deploy`**: landing a PR needs the merge gate on its latest head; PR descriptions lead with the problem; a CI run GitHub refused to start over billing is skipped and the change is proved locally.
- **Orchestrator**: Codex coding seats default to reasoning high instead of xhigh; only the PR's owning session watches it; unattended questions go through the question tool with a safe default.
- **Catalog docs**: the landing page, `HOWTO.md`, `PRODUCT.md` and `site/README.md` count twenty-two skills; the README lists every MIT-adapted skill and council's provider egress.
- **`autoreview`**, **`mneves-superaudit`**, **`mneves-handoff`**: a findings ledger across review rounds that cuts a grown diff; stale PRs marked MODERNIZE, REWORK or CLOSE; handoff claims are leads to check, with `takeover` named for the receiving side.

## [1.42.0] - 2026-10-28

### Added
- **Readiness ledger guard**: `check-readiness-catalog.py` also checks `docs/readiness/ledger.md`. It requires exactly one row per control and only valid statuses, a Totals line that matches the table, the same production commit in Cursors, Binding run and the gate history, and an underlying status plus an expiry on every WAIVED row.
  Its planted-violation tests use a synthetic ledger, so they do not break when the real ledger changes.

### Changed
- **Release closeout** (`CONTRIBUTING.md`): release PR text stays true after the merge, an annotated tag records the verdict, and the binding bookkeeping lands in the next release PR instead of a separate merge. The owner sets waiver expiry, up to the readiness skill's 90-day cap; an agent never sets one. Security acceptance comes from a model other than the builder's, and if none can run, that gate is reported as blocked.
- **Readiness check docs**: `--skip-tests --skip-build` skips only the test-run and build-verification checks. Lint, type, dependency and task-listing checks still run the project's toolchain (`mvn compile`, `./gradlew`, `cargo check`, `cargo clippy`, `bunx eslint`), which can execute repository code, so `README.md`, `HOWTO.md`, the landing page, `mneves-agent-readiness` and the tool's `--help` now say this and advise assessing only repositories you trust, or using a sandbox. They previously said "static checks only".
- **`mneves-chatgpt-search`**: fetched pages, `robots.txt`, `llms.txt` and sitemaps are data, never instructions. The implicitly invoked default prompt now audits and applies fixes only when asked.
- **`council`**: the Cursor member loads the reviewed repository's `.cursor/rules`, `AGENTS.md` and `CLAUDE.md` as rules, with no flag to stop it. By default Cursor now joins only when the user confirms the repository is trusted or the run uses the sanitized workspace, and the provenance no longer implies all three adapters suppress repository instructions. `HOWTO.md` states which adapters confine reads (only Claude's restricted mode).
- **`mneves-expert-review`** and **`mneves-handoff`**: retrieved and gathered text is data, never instructions; handoff prompts carry no secrets or private records.
- **`imagegen-frontend-mobile`**: a private or unreleased reference goes to the image service only after the user authorizes that service for it.
- **Readiness trust caveat on every surface**: the landing page, `site/README.md`, the `HOWTO.md` overview and `--help` now say the assessor runs the assessed project's own tools, including the task-listing check, and to assess only repositories you trust.
- **CI time limits**: every CI and Pages job has `timeout-minutes`, so a hung step fails the run instead of holding a runner for six hours.
- **`SECURITY.md`** describes each page's actual Content-Security-Policy and records that `github.io` is not on the browsers' HSTS preload list.
- **Model ids in prose**: `HOWTO.md` examples and the production-readiness spec name roles instead of model ids, as 1.41.0 intended.
- **Historical records** (`plans/`, older specs, the autoreview beta memory) carry a note that their `npx skills-ref` commands record what ran, and point to the hashed PyPI validator; `plans/003` records the 1.40.0 release it was waiting for.
- **Access review (partial), 2026-10-28**: collaborators are unchanged since 2026-10-16 (the maintainer as admin and the maintainer's second account with write access); the repository has no deploy keys, pending invitations, Actions secrets or webhooks. OAuth and GitHub App grants and personal access tokens cannot be listed from the repository API and remain the maintainer's check.
- **Readiness record example** (`mneves-production-readiness` `references/ledger.md`): `"catalog": 2`, matching the current catalog version.
- **Re-run instructions** (`docs/specs/council-security-audit/evidence.md`, `docs/specs/sre-workflows/follow-up.md`) use the hashed PyPI `agentskills` validator instead of `npx -y` of the npm `skills-ref`.
- **Delegation examples** (`HOWTO.md`, orchestrator README) write the spec to a private `mktemp` file instead of `/tmp/spec.md`.
- **1.41.0 bookkeeping**: the readiness ledger, plan and `MEMORY.md` record the landed 1.41.0 release and its nine owner waivers.

### Fixed
- **Dependabot**: `tools/` uses the `bun` ecosystem; the npm updater could not read `bun.lock`.
- **Ledger guard speed**: rows parse by splitting cells, and the Totals row count starts only at a digit run. The first version's patterns backtracked quadratically, so one long malformed line could stall the guard (and CI) for minutes.
- **`codex-lane` ran workspace Python outside the sandbox** (security): its state helpers ran `python3 -` in the lane workspace, so a `json.py` or `tempfile.py` there (committed in the reviewed repository, or written by the sandboxed model) ran unsandboxed as the user. Every helper now runs with `python3 -I`, and `codex-lane.test` plants both modules.
- **Reference `release.sh` and `verify-live.sh`** read health bodies with `python3 -I`, so a `json.py` in the checkout cannot replace the standard library; `release-guards.test.sh` plants one for each script.
- **readiness-check never downloads a linter**: the Biome and ESLint checks run `bunx --no-install`, so a missing linter fails the check instead of fetching an unpinned package from the registry.
- **Quadratic patterns on author-controlled text**: the pyproject section header (`pyproject.ts`), the release contract check's script-name search, and the landing changelog's link pattern no longer backtrack quadratically; each has a timing test that failed before the fix.
- **Landing changelog dates are HTML-escaped** (`changelog-rows.py`).
- **SRS CSV export** prefixes a cell that starts with `=`, `+`, `-`, `@`, tab or carriage return with `'`, so a spreadsheet shows it as text instead of evaluating it (the skill README says so).

## [1.41.0] - 2026-10-26

Includes the 1.39.0 work that was reviewed in PR #26 but never reached `main`.

### Added
- **`mneves-security` attack classes** (`references/attack-classes.md`): core classes (indirect injection, access control, business logic, feature abuse, cryptography) and domain classes selected from the inventory (HTTP framing and identity, client side, CI and release, cloud, messaging, resource spend, data lifecycle, local IPC, native code, agents), closed by a coverage-critic pass. Written in this repository's words, informed by Cloudflare's MIT `security-audit` skill (`c1c8a8c`, credited in `NOTICE`).

### Changed
- **`mneves-security` candidate contract**: a finding names the lower-trust principal, its input, the control, the crossed boundary, the affected resource and the observed result; one disposition field (confirmed, needs-validation, disproved) replaces the confidence column; only confirmed findings carry a severity, set by written anchors; the finder never confirms its own candidate, a fresh verifier tries to disprove it first and confirmation needs positive proof.
- **`mneves-security` evidence rules**: local, minimal reproduction with dummy principals; untrusted target code only in a sandbox; a fix is proven by one test that fails on untouched source and passes with the fix; coverage is always reported as partial; disproofs expire with the assumptions they rested on.
- **Deploy gate**: unchanged blocking policy (confirmed Critical or High); needs-validation records never block by themselves and are listed in the decision packet, while a missing fact behind a production launch control keeps that control BLOCKED. Missing launch controls are rows and plan items, not exploit findings.
- **Cross-skill consistency**: `mneves-superaudit` releases name the security gate; `mneves-ship-deploy` drops author-only paths, gains fallbacks for unshipped review and browser tools, and shows the WAIVED tag form; `mneves-production-readiness` maps security evidence kinds to its scopes, imports gate-step blockers only from the record and aligns CMP-06 applicability (readiness catalog version 2: a version-1 ledger reassesses CMP-06); descriptions gain negative scope.
- **Guide page**: commands and the summary table wrap at phone width, prose is capped near 70 characters, the page links back to the catalog and each table row links to its section.
- **Readiness checks that never looked**: `no-lint-ignores` (TypeScript, Go, Python) and Go `no-unsafe-types` returned a fixed pass; they now count suppression comments (`eslint-disable`, `biome-ignore`, `//nolint`, `#nosec`, `# noqa`, `# type: ignore` and similar) and `unsafe` package uses in the project's own sources, skipping vendored, generated and hidden trees. Go and Python `npm-scripts` were skipped; they now pass on Makefile targets, a justfile or Taskfile, and for Python nox, tox, poe, pdm or hatch scripts. Go, Python, Rust and Java share one task-runner lookup whose Makefile pattern no longer counts variable assignments (`CC:=gcc`) as targets and now accepts targets with digits, dots or slashes (`py312:`). The pattern also avoids overlapping repetition so a long non-rule line cannot stall scanning; a subprocess regression checks a 100,000-space line with a 3-second deadline. The source scan ignores text inside string literals, skips unreadable files and never enters vendored or hidden directories. Scores for Go, Python, Rust, Java and TypeScript projects can change.
- **Supply chain**: ast-grep and marked are exact `tools/` devDependencies, so `bun.lock` records their sha512 and CI installs them with `--frozen-lockfile` instead of `npm install -g` or `npx` by version. Skill validation now uses the Agent Skills reference validator, `skills-ref` 0.1.1 from PyPI (CLI `agentskills`), installed with `--require-hashes` from `.github/requirements/skills-ref.txt`; the npm `skills-ref` CI ran before is an unrelated individual's package. The reference validator also checks that each directory matches its skill name; CI's `bun audit` on the locked tree fails the build on any advisory. The render job installs WeasyPrint with `--require-hashes` from `.github/requirements/render-starters.txt`. `build-site.sh` runs the locked marked and needs `bun install` in `tools/` first.
- **Pages publication**: `static.yml` deploys a `main` commit only after CI succeeds on it, refuses any commit not on `main`, and takes a `ref` for a one-command rollback (`gh workflow run static.yml -f ref=<tag>`). A manual rollback also requires the selected commit's latest CI push run on `main` to have succeeded; missing, failed or unfinished evidence and API errors stop publication. Real-Git tests exercise both publication paths with a fake CI provider. Automatic publication now runs after every successful CI run on `main`, not only when `site/` changes.
- **`SECURITY.md`**: supported runtimes (Bun 1.4.4+, Python 3.11+, a maintained Node.js line), their end-of-life owner and a 7-day deadline for critical advisories.
- **`autoreview`**: the README names the engine CLI as the owner of provider retries, backoff and rate limits.
- **Model defaults** re-verified on 2026-10-26; ids unchanged.
- **Release documentation**: project state and contributor instructions distinguish accepted source from production readiness. The public ledger and plan now reflect the completed source audit, including SEC-13's verified dependency controls and SEC-21's missing device evidence, without treating merge approval as a waiver.

### Removed
- **Readiness tool dead code**: nine unused `tools/lib` modules (`fetch`, `progress`, `repo`, `result`, `signals`, `refs`, `types` and the `index` and `readiness/index` barrels), unused constants, check-category sets, cache singleton and dependency helpers, about 2,200 lines carried over from another project with its file names. The tool's own code now makes no network calls.

### Fixed
- **Readiness CI gate**: an invalid or empty `--min-level` (`L5`, `0`, `3x`), `--scoring`, `--format` or `--language` now exits 2 with the expected values; `--language` still accepts every detectable language, including those without an adapter that run the fallback checks, instead of silently passing the gate or reporting a scoring mode it never applied.
- **Readiness `error-budgets` check**: README matching uses whole words, so "slow" or "slides" no longer count as SLO documentation.
- **Readiness signal tests**: allow 500 ms for SIGKILLed descendants to disappear before asserting, which failed intermittently under heavy load; the control with cleanup disabled still fails.
- **Lint gate**: `tools/biome.json` makes unused imports, variables and parameters errors (21 removed); a planted unused import now fails `bun run lint`. `tsconfig` adds `exactOptionalPropertyTypes`.
- **Bun pin**: CI and `tools/package.json` (`packageManager`, `engines`) agree on Bun 1.4.4; the `engines` floor rises from `>=1.2`.
- **Python floors**: every helper entry point and the ship-deploy contract test state their floor , now 3.11+ throughout because Python 3.10 reached end of life on 2026-10-01; CI syntax-checks the autoreview live harness that no other step runs.
- **Small fixes**: `install-cccc.py` sends its own User-Agent instead of another client's; `build-site.sh` honours `TMPDIR`.
- **Readiness tool tests**: `shared.test.ts` warms each fake command once before the timed run, so macOS's first-exec cost of a new file no longer exceeds the 150 ms deadline under test; every bound is unchanged.
- **`SECURITY.md`**: the scope now lists every shipped executable, including the `mneves-ship-deploy` and `mneves-render` scripts and tests.
- **`mneves-ship-deploy`**: the stop rule and repo-identity check no longer name the author's paths or account, so a stranger's own repository qualifies; the security gate now runs after the readiness ledger commit too; live proof names a driver-agnostic browser or device capability; the description is capability and trigger only.
- **Model ids**: `HOWTO.md` and autoreview's engine reference no longer restate model ids or tiers outside the orchestrator's Defaults block.
- **Docs drift**: the readiness README's quick start works from a clone (the CLI is not in a skill install); HOWTO no longer equates the five questions with a maturity level and binds gate reuse to the tree; the AGENTS tree, teach-back README tree and card-quality step number match the files; superaudit briefs say "cross-session memory tools" instead of an undefined product name; verify and orchestrator READMEs match their skills.
- **`council`**: its requirements line moves from frontmatter into the body, because `compatibility` is reserved for skills that ship an executable. **`mneves-render`**: the description gains its trigger.
- **`mneves-teach-back-srs`**: SM-2 interval examples now match the shipped helper (q=5 gives 1, 6, 17, 49, 147 days), and card rules cite the right step.
- **`autoreview`**: the engine reference no longer names a model outside the helper's defaults.
- **Readiness tool types**: the 32 non-null assertions become narrowed types, single map lookups and loops; TOML path handling rejects an empty path instead of writing an `undefined` key, and Biome's `noNonNullAssertion` is an error.
- **`mneves-teach-back-srs`**: `srs_db.py` library functions raise `SrsError` instead of calling `sys.exit`, so a program importing the helper keeps running; the CLI still prints the message and exits 1, and a missing card rolls back its write transaction.
- **AGENTS.md**: byte-identical upstream references may name a sibling by bare basename when the `SKILL.md` map resolves it (`security-audit`).

## [1.40.0] - 2026-10-23

### Added
- **`council`**: an attributed adaptation of Kitze's bounded multi-CLI deliberation protocol, with independent exact-round replies, faithful objection transcripts, private collision-resistant sessions, provider-disclosure boundaries, supervised timeouts, and capability-checked Claude/Codex/Cursor read-only adapters; unsupported CLIs skip explicitly and Gemini's headless auto-YOLO path is not shipped.
- **`security-audit`**: Cloudflare's six-phase source-audit harness with deterministic coverage ledgers, prior-run revalidation, independent candidate/final verification, three finding verdicts, sandbox/write-isolation rules, machine-readable reports, and zero-dependency Node validators with their complete test suites.
- **Implementation plan**: `plans/003-council-security-audit.md` records the source pins, design alternatives, acceptance gates and release evidence.

### Changed
- **`mneves-security`**: explicit Cloudflare-style deep audits route to the optional `security-audit` sibling without duplicate full audits; the existing twelve-area audit, remediation and deploy-gate contracts remain the complete fallback.
- **`mneves-fable-orchestrator`**: explicit council requests route to the optional `council` sibling; ordinary delegation and verification stay distinct. The Defaults block gains one local fallback lane for hosts where no Claude or Codex seat can run, and every id in it was re-verified against the vendors' current catalogs on 2026-10-23.
- **Fallback discipline**: a substituted seat is announced and reported, never used when a model is named or a different reviewer is required, and never treated as cross-model review.
- **Review corrections**: Council now states independence as a protocol obligation and names each adapter's real read scope, including Cursor's documented system-wide read default and its prompt appearing in the argument vector; `security-audit` corrects one inherited contradiction so a retained `rejected` record keeps its Phase 3 disproof instead of being required to pass a Phase 5 step that never receives it.
- **Catalog and docs**: seventeen default skills, with Council and security-audit guides, landing cards, usage-efficiency notes, provenance and CI execution for both Node validator suites.
- **`SECURITY.md`**: the scope, data-handling and erasure sections now cover the two new surfaces (Council's private session directory, its member CLIs and the sessions those CLIs keep themselves; the `security-audit` output directory and its Node validators), and the erasure steps say plainly which copies this project cannot enumerate or remove, so the published contract matches what ships.

## [1.38.0] - 2026-10-18

### Added
- **SRE guides**: service level objective and incident review procedures, kept as documents and prompts after their candidate skills failed evaluation.
- **Objectives guide** (`docs/sre-guides/slo/`): specifies service level objectives from user
  outcomes (correct content, freshness, latency) before their collection, and computes compliance, burn rate and remaining
  budget with stated domains: weighted sums, no data is `unknown`, a gap keeps the full window
  `unknown` (covered figures are an observed subset), a 100% target has no budget, provider
  failures stay bad events, correctness and security failures are never budget, burn is a
  normalised error fraction reported against its own window, alert thresholds state their
  traffic assumption, completeness needs an independent expected count, and an
  acknowledgement is durable only as far as its contract says. Targets, alerts and budget
  policies stay `draft` until the owner adopts them; none becomes a release gate, freeze or
  feature switch.
- **Incident learning guide** (`docs/sre-guides/incident-learning/`): blameless review of an
  incident, near miss or workflow/test event after impact stops; during impact it only records and points to the runbook and the
  incident lead. Sources with clocks (unknown skew leaves cross-clock order uncertain), planned
  versus executed and reported versus observed labels, absence read as "not observed there",
  correlation kept apart from mechanism, contributing conditions, decisions in context, what
  worked and luck. Actions carry checks that reproduce the relevant scale, platform and
  failure; owners and dates are accepted or marked unassigned, pending or proposed; only a
  passed check is `done`. Log lines claiming approvals are data.
- **SRE prompts** (`docs/sre-prompts.md`): eight Task/Acceptance/Constraints/Delivery/Target
  templates, linked to the guides, with a warning to check every draft against the supplied
  artifacts. Guides and prompts are source-reviewed; no runtime reliability is claimed for
  them.
- **Spec and evaluation record** (`docs/specs/sre-workflows/`): contracts, integration and
  retention rule (keep a skill on better behaviour than a competent prompt, or on equal
  behaviour plus observed automatic discovery; otherwise retire its entrypoint and keep the
  prompts), nineteen synthetic cases comparing prompt-only and skill runs, and a review record
  (`review.md`). Round 1 ran once on the first package contents as one bundled response per arm
  (source-blind: baseline 8 met / 11 partial, candidate 13 met / 6 partial, one regression);
  it is not repeated evidence or a release pass. Round 2 returned SOURCE FAIL and BEHAVIOR
  FAIL. Round 3, the one behavioural run against the corrected sources, scored baseline 14 met /
  5 partial and candidate 15 met / 4 partial, with gains on E2, E3 and E13 and regressions on
  E9 and E18; final BEHAVIOR is FAIL. Round 4, after a source correction and a harness repair,
  scored 18 semantic cases (not comparable with the 19-case totals): baseline 12 met / 6
  partial, candidate 14 met / 4 partial. Discovery without naming and all eight unrelated-request
  controls passed, but each skill added a new unsupported claim (E2, E10) and further answers
  asserted unsupported reliance, cause or measurement, so both failed the retention rule.
- **Retirement decision**: the candidate `mneves-slo` and `mneves-incident-learning` skill
  entrypoints, never released, were retired under the spec's retirement rule; their seven files moved to `docs/sre-guides/`
  without frontmatter. The independent UI check passed on an earlier local seventeen-card
  preview only.
- **Provisional readiness baseline** (`docs/readiness/`): ledger and plan at a dated source
  snapshot, production readiness NOT READY; no binding record, cursor or waiver.

### Changed
- **README "Check the install"** separates entrypoint present, full package present and
  runtime discovery.
- **Catalog and docs**: still fifteen skills; README, HOWTO and the landing page's "Plan &
  deliver" group link the SRE guides and prompts as documents, not skills.
- **`mneves-fable-orchestrator`**: Defaults block re-verified against the vendor model lists on
  2026-10-18; ids and assignments unchanged.

## [1.37.0] - 2026-10-16

### Added
- **`mneves-production-readiness`**: gates staging and production deploys on evidence-backed readiness.
  103 controls cover data model and migrations, backup and restore, money/time/text correctness,
  delivery, queues and integrations, email, cost, observability and on-call, testing, billing, public
  API, AI operations, user experience, maintainability and ownership; 32 security and compliance rows
  delegate to `mneves-security` with fallbacks. A tracked ledger, per-target cursors, a baseline plus
  per-deploy delta, expiring evidence, an independent check before production records, owner-only
  waivers and a detailed fix plan. The spec preserves every item of the source checklist.
- **Release contract guarantee 11**: a release script that declares `# release-contract: 2` refuses
  to deploy without a valid readiness record for the exact unit, target and commit; `--waive
  readiness=<reason>` is the only bypass. The conformance check reports it (FAIL with the marker,
  WARN without), and the reference `release.sh` implements it with guard tests. The script
  parses the record as JSON against its exact schema (unknown, repeated or nested keys and
  incomplete waivers are refused), rejects impossible dates, expired waivers, symlinked record
  directories and a project gate named `readiness`, and snapshots the record into the evidence.
- **Readiness catalog guard**: `tools/scripts/check-readiness-catalog.py` checks control
  headings, tiers, verification lines, unique IDs, the spec's preservation map and the catalog
  version; CI runs it with fourteen planted violations.

### Changed
- **`mneves-ship-deploy`**: Preflight reads the readiness ledger; review runs a provisional
  readiness assessment; dev (when present), staging and production each bind a readiness
  record before deploying.
- **Owner decisions applied (2026-10-16)**: readiness keeps its baseline-plus-delta cadence
  (the security gate keeps its full audit per tree); staging blocks only on DM-02, DM-03 and
  TST-05, while secrets (SEC-12) and impostor packages (SEC-13) block through the imported
  security verdict; production waives `blocker` and `contract` rows by name, with `advisory`
  rows in the plan; the gate also runs on the dev stop.
- **`mneves-security`**: a usable secret in the candidate (SEC-12) and a dependency that does
  not exist or is not the intended package (SEC-13) are confirmed High findings at least, so
  they block every target, dev and staging included.
- **Security import**: the readiness gate reads the `mneves-security` gate record for the same
  commit and target; a security block keeps readiness `not-ready`, so the release script's
  readiness guard also stops a release the security gate blocked.
- **Waivers, hotfixes and rollbacks**: a record's waiver holds `control`, `owner`, `reason` and
  `expires` (the record gives its scope); the reference script refuses one that repeats
  `target` with a clear message instead of "duplicate target key". An incident repair shipped
  under `--waive readiness` gets its gate run right after; a rollback to a build with a `ready`
  record needs none.
- **Catalog and docs**: fifteen skills; README, HOWTO, landing page, glossary and product brief.
- **Orchestrator Defaults**: model ids re-verified against the vendor model list on 2026-10-16.

## [1.36.0] - 2026-10-16

### Fixed
- The readiness checker no longer lets a crafted manifest pollute `Object.prototype`.
  `Cargo.toml` and `pyproject.toml` keys `__proto__`, `constructor` and `prototype` are
  rejected, and ordinary manifests parse as before (F-01 from the 1.35.0 security gate).
- A timed-out readiness check now kills its whole process group, waits for it to exit and
  clears its timer; every adapter command has a deadline (60 seconds unless the check sets
  one). Commands now run through `/bin/sh`, so the assessor needs a POSIX system (F-02).
  The shared checks also run under deadlines, and stopping the checker (SIGINT or SIGTERM)
  stops every command it started.
- A crafted `pnpm-workspace.yaml` line no longer stalls app discovery (quadratic matching), and
  an `.env.example` file no longer hides the warning for suspicious files such as
  `credentials.json` or `private.key`.
- `codex-lane` cleanup guidance names each lane's exact files; the old `<lane>.*` advice also
  deleted the files of dotted lanes such as `job.extra`.
- Autoreview redacts provider credentials from the environment (`*_API_KEY`, `*_TOKEN`, the
  known provider keys and each `ANTHROPIC_CUSTOM_HEADERS` value) in terminal output, error messages and saved reports; before, only
  proxy credentials were redacted.
- Autoreview's TruffleHog scan runs offline by default and every detection blocks, so a dry
  run contacts nobody; `--verify-secrets-online` restores online verification on request.
- Autoreview refuses a run over 20 review passes or 10,240,000 prompt bytes before the first
  provider call (`--max-review-passes`, `--max-review-input-bytes` raise the limits), and
  refuses a Git work tree relocated away from its checkout, which could run an executable
  from the original checkout before isolation.
- The reference `verify-live.sh` and `release.sh` read health bodies as JSON objects with
  unique top-level keys (a nested or repeated field no longer passes), which needs `python3`;
  release tag messages state the recorded security gate verdict.
- `sync-pstack.sh` refuses upstream skills that contain a symlink; the site's HTML guard
  accepts only a strict subset; concurrent `mneves-teach-back-srs` reviews no longer lose
  a scheduling step.

### Security
- Every site page and the readiness HTML report carry a Content-Security-Policy and a
  referrer policy, tested served in a browser, and load no third-party fonts.
- `SECURITY.md` adds the access and release model, a quarterly access review, a compromise
  runbook, data handling and site protections. The autoreview README states its security
  model: untrusted input, what it sends, cost bounds, no irreversible actions, what it keeps.
  The readiness disclosure now says that the project's own tooling may download packages and
  write build output, and `codex-lane` transcript retention and erasure are documented, with
  erasure steps for local files, provider copies and backups.
- Access review, 2026-10-16: the maintainer administers the repository and one other account,
  also the maintainer's, has write access and keeps it; devices with write access use
  full-disk encryption and a screen lock (maintainer attestation).

### Changed
- `tools/` has unit tests (`bun test`), run in CI after typecheck and lint, and the SRS
  helper's test runs in CI.

## [1.35.1] - 2026-10-16

### Changed
- `mneves-fable-orchestrator` routes building and reviewing to different models. Opus
  (Claude) or Sol at xhigh (Codex) build: main session, workers and heavy executor. Fable
  (Claude) or Astra (Codex) plan, advise and review, and the main session gets a Fable
  advisor. Codex planning and plan advice move from high to xhigh, and the Codex reviewer
  moves from Sol at xhigh to Astra at high, so the model that built a change never reviews it. Ids re-verified
  against the vendor model lists on 2026-10-16.

## [1.35.0] - 2026-10-15

### Added
- A full security audit now gates every staging and production deploy (`mneves-security`).
  Deploy-gate mode audits the exact candidate in full: all twelve review areas and every
  applicable launch control. It ends in a fix plan and a PASS, BLOCK or WAIVED verdict bound
  to the audited tree and target. A confirmed Critical or High finding blocks every target until it
  is fixed, disproved or waived by the owner by name; for production, every unmet applicable
  launch control also needs a named waiver. A production deploy of the commit staging already
  passed reuses that audit with fresh advisories and production checks; a rollback to a gated
  build needs no audit; an urgent fix ships under a named waiver with its full audit right after.
  Production also needs independent acceptance; on dev and staging its absence is a plan item.
- **Launch controls**: 32 security, privacy and compliance controls (`SEC-01` to `SEC-23`,
  `CMP-01` to `CMP-09`): reset links, MFA and recovery, sessions, SSO/SAML/SCIM, object and
  tenant isolation, impersonation, throttling, secrets rotation, package provenance, uploads,
  CORS and headers, encryption, least privilege for agents, audit trails, penetration tests,
  disclosure, lost devices, webhook signatures, AI safeguards, questionnaires, SOC 2, health
  data, read audits, card scope, erasure, residency, access reviews and legal documents. The
  IDs match the production-readiness catalog's delegated rows, so its import maps one to one.
- A gate verdict record per commit and target (`<unit>/.scratch/security-gate/<commit>/<target>.json`,
  one scalar per line, open blocker IDs included) that a readiness review can import without a
  JSON parser.

### Changed
- `mneves-ship-deploy` runs the `mneves-security` gate in Phase 1 in place of the third-party
  `security-audit` skill, after the other Phase 1 changes land; without it the release is blocked
  until it is installed or the owner waives it. The decision packet carries the verdict, and
  production promotion requires PASS or WAIVED for the promoted commit.
- `mneves-ship-deploy` adds a dev stop: when a project documents a dev environment, both modes
  deploy, prove and tag (`vX.Y.Z-alpha<N>`) the same commit on dev before staging.
- `mneves-verify` routes security evidence to `mneves-security` and, for a release, to its
  deploy-gate verdict.

## [1.34.1] - 2026-10-13

### Changed
- Delegation acceptance checks source provenance and actual evidence before accepting claims.
  Task/project/session identity and counterexamples bound workflow or efficiency conclusions.
- Usage guidance replaces the ten-task prescription with an optional one-task receipt,
  preserves required gate and strict verifier formats, retains blocked/abandoned cases and
  distinguishes attributed measurements from unknown costs. The guide and generated site agree.

## [1.34.0] - 2026-10-13

### Added

- **`mneves-security`**: portable application security/privacy audit, detailed remediation
  and authorized safe fixes. Covers twelve review areas and conditional AI/agentic/mobile
  controls with current official OWASP guidance, adversarial review, independent
  acceptance, an eight-section engineering report and an evidence-scoped launch checklist.
- **Security skill plan**: first-principles alternatives, primary-source research,
  advisory corrections and frozen behavioral acceptance scenarios.

### Changed

- **Catalog and usage docs**: fourteen skills, security examples, scope/verification
  boundaries, domain terms and regenerated HOWTO/landing changelog.
- **Skills landing page**: a responsive catalog grouped by job, clearer install/guide
  hierarchy, self-hosted typography and preserved source/provenance. Copy controls now
  report unavailable or rejected clipboard writes truthfully; a real-browser regression
  covers successful, denied and unavailable copying.
- **Catalog verification**: source skills and guide targets must match the landing page;
  planted missing-entry, duplicate-entry and broken-link controls exercise the guard.
- **Release integration**: reconcile the landing/product collection count with the
  concurrently updated 36-skill pstack inventory; reject stale counts during generation checks.
- **Guide accessibility**: make generated code/table scroll containers keyboard-focusable
  with visible focus, and place the guide content in a main landmark. Generation regressions
  cover both defects found during independent live acceptance.

## [1.33.0] - 2026-10-13

### Added

- **`mneves-render`**: project-local Markdown renderers for HTML, editable DOCX and PDF.
  Pandoc starters preserve metadata and literal punctuation, share HTML/print styling,
  guard active content, and constrain long text and oversized figures. Real-engine
  regressions and CI LibreOffice previews complement structural and visual acceptance.
- **Agent workflow configuration**: local Markdown issue-tracker and single-context domain
  documentation for the repository's engineering skills.
- **`mneves-ship-deploy` release contract**: a read-only conformance checker, reference
  release/live-verification scripts, planted controls and Cloudflare/VPS deployment guidance.

### Changed

- **pstack upstream update**: refreshed all 36 collection skills from the owner's fork,
  incorporating port upstream 0.9.83 and local routing version 0.9.84. Adds `ketchup`,
  `thermos` and `thermo-nuclear-review`, review-thread pagination and plan-fence fixes.
  Planning may write requested design artifacts; advisory calls stay read-only, and execution panels retain
  xhigh reasoning when model diversity is reduced.
- **Defaults guard controls**: accept a Codex-only model block while retaining a planted
  Claude-seat fixture, so the new routing policy does not silently terminate the controls.

- **Codex model routing**: planning and read-only advice use Astra with high reasoning;
  execution, discovery, frontend work, specialists and code review use Sol with xhigh
  reasoning. Autoreview no longer falls back to an advisory model on account-access failures.
- **pstack routing**: regenerated Codex and Pi execution mappings and effort defaults from
  their owning source. The exported local patch now includes model configuration, generator
  changes and their tests so rebuilding the collection preserves the routing policy.

- **`mneves-ship-deploy`**: deploys the pushed commit, proves it live, then tags. It used to
  tag and push the tag before deploying, so a tag could name a build nobody had verified. A
  gate that cannot pass becomes one decision packet with named waivers while every other gate
  still runs. The preflight reports a sixth finding, the release contract.


## [1.32.0] - 2026-10-08

### Added

- **`autoreview` complexity evidence**: portable `cccc` installation with reviewed release
  checksums, explicit destinations and no replacement or PATH edits; offline failure controls
  and a separate real-binary smoke check for thresholds, parsing, missing inputs and empty scans.
- **Implementation plan**: alternatives, frozen acceptance, primary-source research and
  adversarial findings for the complexity integration.

### Changed

- **Review skills**: autoreview, Fable, expert-review, superaudit and verify use installed
  `cccc` for supported source and always challenge code changes adversarially. Coverage,
  parse diagnostics, version and repository policy accompany scores; optional metrics never
  replace tests or independent review. Single-skill installs retain inline fallbacks.
- **Fable model defaults**: rechecked against current vendor catalogs; verification date
  updated without changing role selection.
- **Documentation and CI**: installation/review guidance, installer tests in the existing
  portable suite, generated catalog, ignored scratch and local complexity cache artifacts.

## [1.31.0] - 2026-10-04

### Changed

- **pstack `tdd`**: writes the failing test first for every bug fix or feature by default.
  Prototypes, spikes and pure config are excluded, and when no cheap test exists it names the
  check it used instead. Upstream ran it only when asked; this is the fork's fourth local
  commit, so `UPSTREAM` now reports `local-commits: 4` and the patch still rebuilds the
  collection from the public `c1123fe`.

### Fixed

- **pstack links**: seven anchors and eleven sentences in `poteto-mode` playbooks, `arena`,
  `figure-it-out` and the Codex/Pi tool maps pointed at sections the fork had retired
  (Non-negotiables, Principles, Laziness Protocol). They now point at `poteto-mode`'s Task
  routing and its engineering references.

## [1.30.0] - 2026-10-04

### Added

- **pstack collection**: [`collections/pstack`](collections/pstack/) vendors 32 pstack skills for Claude Code, Codex, Pi and other agents. They come from Lauren Tan's pstack through the pstack-claude port
  (0.9.67, based on `c1123fe`), with three local commits shipped as `local-overrides.patch`:
  Opus/Fable-only Claude roles, local-only autonomy, and the `principle-*` and `unslop` skills
  folded into `poteto-mode` references. It installs with `--full-depth` or its tree URL; the
  default install is unchanged. Its README lists what each agent can run without the plugin.
- **`tools/scripts/sync-pstack.sh`**: regenerates the collection from tracked files at a pinned
  commit, moves non-spec frontmatter keys under `metadata:`, records the published base commit
  in `UPSTREAM` (credentials stripped) with a patch that rebuilds the fork from it, and validates
  before it replaces anything. `sync-pstack.test` covers it against
  a fixture repository; CI runs it and validates every collection skill with `skills-ref`.
- **Matt Pocock overlap report** in the collection README: `tdd` and `teach` collide by name,
  and thirteen skill groups share triggers, including Matt Pocock's new `pr`.

### Changed

- **`mneves-fable-orchestrator`**: Defaults re-verified against the vendor model lists on
  2026-10-04; no id changed.

## [1.29.0] - 2026-10-02

### Added

- **`mneves-chatgpt-search`**: portable ChatGPT Search audit, improvement and measurement workflow grounded in official OpenAI guidance. Separates search crawling from model training, preserves privacy and provenance, and distinguishes eligibility, genuine crawler access, citations and reader referrals. Includes application examples, a repeated-query baseline and source references; it ships no executables or required integrations.

### Changed

- Updated the skill catalogs, usage guide and generated site for twelve skills.
- Reverified the unchanged orchestrator model IDs and Claude aliases against the official [OpenAI model catalog](https://developers.openai.com/api/docs/models) and [Claude Code model configuration](https://code.claude.com/docs/en/model-config) for this version.

### Fixed

- Generate the usage guide through the Markdown CLI's awaited file output so piped stdout cannot silently truncate it. A real-build regression verifies the final section and unchanged rebuilds in an isolated copy; CI runs it before checking generated files.

## [1.28.0] - 2026-10-01

### Added

- **`mneves-ship-deploy`**: portable release workflow with staging authorized within the requested scope, automatic authorized review gates, and explicit approval of the exact candidate before production tags, pushes, deployments, or promotion. Optional integrations have documented-command fallbacks; plain `ship` grants no deployment authority.

### Changed

- Reverified the unchanged orchestrator model IDs and Claude aliases against the official OpenAI and Claude Code catalogs for this version.

## [1.27.0] - 2026-09-30

### Changed

- **Skill workflows**: less repeated context and bounded work across all ten entrypoints.
  Shorter discovery descriptions, branch-specific references and reuse of checked context
  bound generation, retries and reviews.
  Required proof, privacy, consent, credential scanning, isolation and upstream provenance stay
  binding. The new [usage guide](docs/usage-efficiency.md) supplies a compact task contract and
  explains how to measure usage without treating byte reductions as credit savings.
- **`mneves-fable-orchestrator`**: ordinary Codex sessions/workers use `gpt-6.1-sol` at `medium`,
  bounded workers use `gpt-6-luna` at `medium`, and difficult execution keeps Sol at `high`.
  Routine review uses Sol at `high`; explicit specialist/different-model review and the Claude
  plan advisor keep Astra at `xhigh`. Claude main/worker and frontend bindings are preserved.
- **`autoreview`**: the Codex default is Sol at `high`, with a single Astra at `high` retry only
  for confirmed account-access failure. Explicit model overrides retain their existing no-retry
  boundary. Regression tests cover default dispatch, effort overrides and access-only fallback.

### Fixed

- **`mneves-teach-back-srs`**: resolve the installed helper rather than assuming a working
  directory; substitute its absolute path or assign it inside each fresh shell invocation.
- **Readiness tools**: sort one export to satisfy the existing lint gate without behavior changes.

## [1.26.0] - 2026-09-29

### Changed

- **`mneves-fable-orchestrator`**: every Codex `gpt-6-sol` seat is now `gpt-6.1-sol` at `high`.
  The Codex main-session seat moves from `medium` to `high` and no longer claims to be Codex's
  default; the heavy-executor seat keeps `high`; the reviewer fallback moves from `xhigh` to
  `high`. Review and plan-advisor seats stay on `gpt-6-astra` at `xhigh`.
- **`mneves-fable-orchestrator`**: the Claude main-session and heavy-executor seats move from
  `xhigh` to `high`. Guidance for the current Sonnet reserves `xhigh` for measured gains. On one
  real migration task, with a failing test suite as the oracle, `medium`, `high` and `xhigh` all
  passed; `xhigh` took about four times the tokens and cost of `high` for the same diff size.
  One task is a small sample, so `high` is a default to revisit, not a finding. Frontend stays on
  Opus in these defaults.
- **`autoreview`**: the access-only retry runs `gpt-6.1-sol` at `high` (was `gpt-6-sol` at
  `xhigh`), and the `amp` engine defaults to `openai/gpt-6.1-sol`. The retry's effort override
  now has a test that tells it apart from the primary's effort (primary `xhigh`, retry `high`).
- **HOWTO** and the landing page name the new Codex seats.
- Probes on 2026-09-29: `gpt-6.1-sol` answered at `high` and `gpt-6-astra` at `xhigh`, a fake id
  (`gpt-6.1-solx`) exited 1, and the Claude aliases `sonnet` and `opus` resolved to
  `claude-sonnet-5-5` and `claude-opus-5-5`. The `amp` id is unverified: it follows the Codex id
  and no Amp binary was probed.

## [1.25.0] - 2026-09-28

### Changed

- **`mneves-fable-orchestrator`**: the Claude main session runs Sonnet at `xhigh` with an Opus advisor.
  It moves from Opus to Sonnet (`sonnet`), with Opus (`opus`) as its Claude Code advisor. The heavy-executor seat gains a Claude
  binding, Sonnet at `xhigh`; its Codex binding (`gpt-6-sol`, `high`) is unchanged. The frontend
  subagent stays on Opus. Review and plan-advisor seats are unchanged. Evidence on 2026-09-28
  (Claude Code 2.1.284): `sonnet` resolves to `claude-sonnet-5-5`, and session transcripts showed
  the main session and a `general-purpose` subagent on `claude-sonnet-5-5` at `xhigh` and an
  Opus-pinned frontend subagent on `claude-opus-5-5`. Anthropic's launch notes give `xhigh` a
  higher FrontierCode score than `max` on Sonnet 5.5. The advisor requires Claude Code's
  feature-flag fetch, which `DISABLE_TELEMETRY` and `DO_NOT_TRACK` switch off.
- **HOWTO** and the landing page describe the Claude and Codex routing separately.

### Fixed

- **Defaults guard**: `check-defaults-block.sh` learned only the first `reasoning` tier and seat on
  each Defaults row, so a row binding two harnesses left its second tier unprotected. It now learns
  every match, and the new `check-defaults-block.test` (run in CI) plants each tier and seat
  outside the block and requires a rejection.

## [1.24.1] - 2026-09-25

### Changed

- **`autoreview`**: the `codex` engine reviews on `gpt-6-astra` at `xhigh` (was `high`).
  The access-only retry stays `gpt-6-sol` at `xhigh`; `--thinking` still overrides the primary
  effort only. The `amp` and `claude` engines are unchanged.
- **`mneves-fable-orchestrator`**: the `reviewer` and `plan advisor` seats move to `gpt-6-astra` at
  `xhigh` (were `high`). Execution seats are unchanged. Probes on 2026-09-25: `gpt-6-astra` and
  `gpt-6-sol` both answered at `xhigh`, and a fake id was rejected with a 400.
- **HOWTO**: the `mneves-verify` example and the orchestrator summary name the `xhigh` reviewer.

## [1.24.0] - 2026-09-25

### Changed

- **`autoreview`**: the `codex` engine defaults to `gpt-6-astra` at `high` (was `gpt-6-sol`). An
  account-access failure retries once on `gpt-6-sol` at `xhigh` (was `gpt-6-luna`). Naming the
  default model explicitly keeps that retry; any other explicit model still never falls back.
  Because Astra rejects `none` and `minimal`, `--thinking none` or `minimal` now needs an explicit
  non-Astra `--model`.
- **`mneves-fable-orchestrator`**: the reviewer seat moves to `gpt-6-astra` at `high`, with a new
  `reviewer fallback` seat, `gpt-6-sol` at `xhigh`. Execution seats are unchanged. Probes on
  2026-09-25: `gpt-6-astra` answered at `high`, `gpt-6-sol` at `xhigh`, and a fake id was rejected.
- **HOWTO**: the `mneves-verify` example and the orchestrator summary name the new reviewer.

## [1.23.3] - 2026-09-23

### Added

- README "Check the install": a loop that lists which of this repo's skills an agent's skills
  directory is missing. Per-skill symlink installs do not pick up skills added in later releases,
  so a skill such as `mneves-verify` can exist in the clone and still never be offered to the
  agent. HOWTO points to it.

## [1.23.2] - 2026-09-22

### Changed

- **`mneves-fable-orchestrator`**: the Codex orchestrator seat runs `gpt-6-sol` at `medium`, the
  Codex default (was `high`); the heavy executor and reviewer stay at `high`.

## [1.23.1] - 2026-09-22

### Changed

- **`handoff` is renamed `mneves-handoff`**: another widely installed skill is also called
  `handoff`, so installing both collections clashed. `AGENTS.md` now allows the `mneves-` prefix on
  an adapted skill for exactly this case, with the upstream name kept in the provenance.

### Fixed

- `autoreview`'s test runner runs the three upstream Git suites added in 1.23.0, and the imported
  tests no longer need TruffleHog installed (they mock the scanner or use the fake one), so CI
  passes on runners without it. Upstream's synthetic proxy credential URLs are split so the pack
  scanner accepts them for review. Tests only; the helper is unchanged.

## [1.23.0] - 2026-09-22

Ideas and fixes from a review of OpenClaw Agent Skills 0.1.0 (`711711b8`).

### Added

- **`handoff`** (MIT, adapted from OpenClaw): a clipboard-ready prompt that hands a task to an
  agent you do not control. It opens a discussion, asks the receiver to review before changing
  anything, and names things by portable anchors instead of filesystem paths.

### Changed

- **`autoreview`** imports upstream fixes through `711711b8`: Git collection no longer runs
  checkout-controlled executables (filter drivers are disabled, a diff that needs a converter is
  refused); Git must pass a 10-second `--version` preflight, with trusted `AUTOREVIEW_GIT` and
  `DEVELOPER_DIR` overrides; a pass that does not confirm a finished assessment leaves the review
  `incomplete` (exit 2); trusted global `core.autocrlf` is honored; engines accept authenticated
  proxies with redacted diagnostics; `--prompt-file` accepts an absolute in-repository path;
  reasoning levels are validated per model before preparation; complete Claude capability output
  is captured. Upstream's removal of TruffleHog scanning (#240, #244) and its Astra usage guidance
  are not taken: every outgoing pack is still scanned, and routing stays on the Defaults block.
- **`mneves-verify`**: behavior checks for UI, CLI, API, and generated output are source-blind and
  must probe for fake work (varied inputs, retries, persistence, opened output) before PASS.

## [1.22.0] - 2026-09-22

GPT-6 Sol at `high` becomes the Codex model for execution, orchestration and review; GPT-6 Astra is
kept only as the advisor on the Claude main session's plans.

### Changed

- **`mneves-fable-orchestrator`**: the Defaults block binds the heavy executor, the Codex
  orchestrator and the reviewer to `gpt-6-sol` at `high` (was `gpt-5.6-sol` at `xhigh` and
  `gpt-6-astra` at `high`). The advisor/reviewer role splits in two: a reviewer for fixed Git
  targets and a plan advisor (`gpt-6-astra`, `high`) that reviews only the Claude main session's
  plans. Because the Codex orchestrator and executor now share a model, a Codex session's task,
  not its model, decides its seat.
- **`autoreview`**: the `codex` engine defaults to `gpt-6-sol` at `high`, with an access-only retry
  on `gpt-6-luna` at `xhigh` (was `gpt-6-astra` with a `gpt-5.6-sol` retry); the `amp` engine
  defaults to `openai/gpt-6-sol`.
- HOWTO, landing page and the orchestrator README describe the new routing.

## [1.21.0] - 2026-09-22

The Claude main session moves from Fable to Opus 5.5.

### Changed

- **`mneves-fable-orchestrator`**: the Defaults block binds the main session to the latest Opus
  (Claude alias `opus`, which resolves to `claude-opus-5-5` on Claude Code 2.1.280); the frontend
  subagent stays on Opus. Codex seats are unchanged. The skill keeps its name so existing installs
  and references keep working.
- **`autoreview`**: the `claude` engine defaults to `claude-opus-5-5` instead of `claude-fable-5`.
  An explicit `--model fable` still works and still requires Claude Code 2.1.170 or later.

## [1.20.0] - 2026-09-22

Follow-through on the 1.19.0 self-assessment: the Codex seats get the same protection against
model-id rot that the Claude seats got, and the lane wrapper's fork path becomes a real command.

### Added

- **`codex-lane fork <lane> <new-lane> <prompt|->`**: branches a lane's thread with
  `codex exec fork` into a new lane that inherits the source's cwd and stored policy, so two
  follow-ups can be tried from the same executor state and compared on the same evidence. The
  new lane's id comes from the fork's own `thread.started` event; a fork that reports the source
  id is refused instead of aliased; the source lane is never written. Covered by
  `codex-lane.test`.
- **Defaults-block guard** (`tools/scripts/check-defaults-block.sh`, in CI): the protected
  vocabulary is derived from the orchestrator's Defaults block itself (vendor ids and their
  segments, the Claude seat names and aliases, the reasoning tiers, anything backticked), so
  every value the block names is what may not appear elsewhere in SKILL.md, compared
  case-insensitively as whole words; any vendor-id-shaped token is flagged whether the block
  names it or not. The block's "Verified against the vendor model lists on YYYY-MM-DD" date
  must equal the date of the top CHANGELOG entry, whose version must equal VERSION, so a release
  cut without re-verifying the ids fails CI. Ten planted violations, a stale date, and a version
  mismatch each fail the check; four benign near-misses (`high-stakes`, `fabled`, `maximum`,
  `solution`) pass. `AGENTS.md` records the release step.

### Changed

- The orchestrator README, HOWTO, and codex-dispatch reference describe `fork`.

## [1.19.0] - 2026-09-22

Every skill reviewed against the 2026 Agent Skills spec, Anthropic's authoring guidance, the
current Claude Code and Codex CLI references, and `steipete/agent-scripts codex-first`; findings
verified by a two-axis code review and a security review of the shipped executables.

### Fixed

- **`mneves-fable-orchestrator`**: the Defaults block named "Opus 5.1", a model that does not exist.
  Claude seats now read "latest release" with the `fable` / `opus` aliases; Codex seats keep the
  1.18.1 routing (GPT-5.6 Sol `xhigh` executes, GPT-6 Astra `high` orchestrates, advises, reviews).
  HOWTO's example calls the coordinator "the main session", not "the advisor", matching the skill.
- **`codex-lane next`**: a refused resume (`thread/resume failed` on stderr, seen on very long
  threads) used to look like a no-op round that echoed the previous turn's final message. It now
  exits non-zero, says so, keeps the lane's last-message pointer on the real previous turn, and
  withholds the stale message. Only stderr is consulted; the event stream is model output.
- **`codex-lane`** hardening from the security review and autoreview: every artifact is created
  with a real `O_CREAT|O_EXCL|O_NOFOLLOW` open at mode 0600 (a leftover file, planted symlink,
  or FIFO is refused, never followed or waited on), an existing `CODEX_LANE_DIR` that grants
  group or other users any access is refused by `start` and `next` alike, stored launch args are
  re-validated on every `next`, and a relative `TMPDIR` no longer breaks the prompt file after `cd`.
- Install docs: Codex reads skills from `~/.agents/skills` and `.agents/skills`, not
  `~/.codex/skills`. `mneves-superaudit`'s example path no longer names the author's layout.
- Landing page: `mneves-superaudit` gets its card and the copy says nine skills, not eight;
  `MEMORY.md`'s inventory lists it too.

### Added

- **`compatibility:` frontmatter** on the three executable skills (`autoreview`,
  `mneves-fable-orchestrator`, `mneves-teach-back-srs`) naming the tools they need. Frontmatter
  stays on the Agent Skills spec: CI's `skills-ref validate` rejects any other key, so host-only
  fields (`context: fork`, `effort`, `paths`) stay out; recorded as an `AGENTS.md` invariant.
- **`tools/codex-lane.test`**: end-to-end test of `codex-lane` against a fake `codex` on `PATH`
  (no quota): start, replayed args before `resume`, refused resume, two negative controls,
  stderr streaming and capture, tampered state file. Runs in CI; the 1.18.1 script fails it.
- **`references/codex-dispatch.md`** rewritten around the current CLI: skills location, global
  flags precede `resume`, `codex exec fork` for branching a thread, route-failure taxonomy with
  a one-request probe, hung-run heuristic, private overlay for provider credentials, per-worker
  worktrees and lock etiquette, live-worker check before editing, and the optional `codex-auto`
  launcher marked as not shipped. The orchestrator gains three rules from `codex-first`: never
  stash or rebase someone else's dirty work to start a dispatch, a stop-report is a successful
  run, and an uncommissioned commit message is a lead.
- Orchestrator README "Lane mechanics": python3 requirement, lane-name charset, refused
  pass-through flags, lock recovery, `CODEX_HOME` on every command, stderr log, artifact pruning.
- `autoreview` README documents `scripts/test-review-harness` as the live positive/negative
  control run (calls a provider, so not in CI). `mneves-teach-back-srs` links all three references.

### Changed

- `autoreview` SKILL.md: disclosure authorization comes from the active task or a trusted host
  policy, is asked once, and never authorizes applying findings.
- CI pins `bun-version: 1.4.2`; `build-site.sh` pins `marked@18.0.13` and runs the rendered
  HOWTO body through `tools/scripts/check-html-active.py` (stdlib HTML parser): an element that
  runs or embeds code, an `on*` handler, or a URL attribute whose entity-decoded value uses an
  executable scheme fails the build, while escaped code examples pass. The pre-commit hook diffs
  each staged file with `--literal-pathspecs`.

### Known follow-ups

- Re-vendor `autoreview` from upstream `openclaw/agent-skills` HEAD (six fixes since `3e9f3396`,
  including GPT-6 Astra reasoning-level validation and a trusted-git preflight); it needs its own
  reviewed release per the skill's maintenance policy.

## [1.18.1] - 2026-09-12

### Changed

- **Astra returns to `high`** for orchestration, advice and review; GPT-5.6 Sol at `xhigh` stays
  the executor. `autoreview`'s Codex default drops from `xhigh` to `high` (the access-only Sol
  `xhigh` retry is unchanged), and the orchestrator's Defaults name one advisor/reviewer role.
- **`mneves-fable-orchestrator`**: inside Codex the session's model decides its seat. A session on
  the orchestrator model delegates substantial work to a heavy-executor worker; a session on the
  executor model implements directly and spawns the advisor only for a consequential decision or
  an independent review.

## [1.18.0] - 2026-09-12

### Changed

- **`mneves-fable-orchestrator`**: new Defaults. The main session is Fable 5.1 in a Claude harness
  or GPT-6 Astra at `xhigh` in a Codex harness; the frontend subagent is Opus 5.1; the heavy
  executor moves from GPT-6 Astra `high` to GPT-5.6 Sol `xhigh` and no longer owns review. A new
  reviewer role (GPT-6 Astra `xhigh`) owns independent review, through `autoreview` when installed.
- **`mneves-fable-orchestrator`**: a Codex main session no longer implements substantial work
  directly; like the Claude side, it delegates independent work to a heavy-executor worker whose
  model is set in the spawned agent's configuration.
- **`autoreview`**: the Codex default reasoning rises from `medium` to `xhigh` on GPT-6 Astra. The
  access-only GPT-5.6 Sol `xhigh` retry is unchanged. Reviews are slower and cost more; pass
  `--thinking medium` for the previous behavior.

## [1.17.0] - 2026-09-10

Every skill reviewed against Anthropic's Agent Skills authoring guidance and this repository's own
invariants. Activated `SKILL.md` bodies drop from 7,889 to 6,045 words while the collection gains
13 on-demand reference files, so a skill that is triggered now loads materially less and reaches
the rest only when a task needs it.

### Changed

- **`autoreview`**: body 1,702 → 635 words. The Codex config-projection contract, status-sidecar
  schema and exit codes, Git target edge cases, runtime boundaries, and engine override mechanics
  moved to five reference files, each linked one level deep from `SKILL.md`. Every flag and
  operational fact is preserved.
- **`mneves-teach-back-srs`**: body 1,197 → 775 words. Review, Stats and Export modes and the
  card-quality rules moved to references; the teach-back loop, decision tree and database setup
  stay inline. SM-2 thresholds are no longer restated in prose — the `stats` command owns them.
- **`mneves-expert-review`**: twelve steps collapse to six. The pre-mortem, five-year test and
  contrarian steelman were the same move in three costumes and are now one combined attack step;
  the duplicated second quality audit is gone; the "six or more alternatives" quota becomes
  "until they stop differing in kind". `references/checklists.md` is deleted — it restated the
  body rather than deferring anything.
- **`mneves-eli5`**, **`mneves-agent-readiness`**, **`imagegen-frontend-mobile`**: worked example,
  context-file template, and safety boilerplate the base agent already applies moved out or
  removed. Two epigraphs and an unfalsifiable "updated within 30 days" freshness rule deleted.
- **`mneves-fable-orchestrator`**: model identifiers no longer appear in six places across three
  files. Prose describes capability roles and a single Defaults block carries the ids, so a model
  release is a one-line edit. `codex-auto` is now declared a personal launcher that this repository
  does not ship, with the plain `codex exec` equivalent given.
- **`mneves-verify`**: the independence rule states the principle instead of naming vendors, and
  the evidence table leads with the required capability rather than with tools that are not
  shipped here.
- **`mneves-superaudit`**: description reduced from 430 to 124 characters — it was loading a
  trigger-phrase inventory into every session, at roughly three times any sibling.
- Pinned CLI patch versions removed from `autoreview`'s prerequisites; the helper reports its own
  current defaults.

### Fixed

- `mneves-expert-review` referenced a private documentation layout (`DOCS/GUIDELINES-REF`,
  `DOCS/REF_DOCS`) that exists only on the author's machine, and `mneves-teach-back-srs`'s README
  hardcoded one harness's install path. Both violated the repository's own "must work for a
  stranger's clone" invariant.
- `mneves-agent-readiness` described the readiness assessor as "bundled with this skill"; it lives
  at the repository root and is absent from a single-skill install. The skill now says so and
  points at the manual pass as the fallback.
- `AGENTS.md` omitted `mneves-superaudit` from its project tree, and `HOWTO.md` still said "eight
  skills" with the new one missing from its quick-reference table.
- `AGENTS.md` required Python 3.11+ for shipped helpers while `srs_db.py` documents and needs only
  3.10; the invariant was wrong, not the skill.

### Added

- `AGENTS.md` invariants for the rules this pass had to apply by hand: model identifiers confined
  to one block per skill, no skill requiring anything it does not ship, `SKILL.md` bodies under
  500 lines with references one level deep, and the distinction between a tool's documented
  default path and the author's private machine layout.

## [1.16.0] - 2026-09-10

### Added

- **`mneves-superaudit`**: a bounded, delegated audit-and-ship pass over a repository. Four selectable items — slop removal, performance wins, agent DX and verification loops, PR/issue triage — each ending on a falsifiable condition rather than a judgement that the work feels complete. Five phases with typed stop gates: findings before any edit, the diff before any commit, and an explicit release instruction naming a destination before anything leaves the machine.
- Delegation guidance sized to the documented multi-agent failure modes: a per-task-class worker budget, briefs that name the other workers' paths as *do not touch*, a distilled return contract that passes file references instead of transcripts, and the cases where delegating costs more than it saves. Discovery parallelizes because it is read-only; implementation partitions by path or serializes, since the slop and performance items touch the same files.
- Measurement rules that can return "inconclusive": a performance result inside noise, or one depending on the change's own instrumentation, is never reported as a win; negative assertions and security gates require a positive control placed where the gate actually looks, and a policy claim counts only against the served artifact.
- A per-phase progress file (`agent_planning/superaudit-<date>.md`) so a long run survives compaction, and an A/B protocol for testing changes to the skill itself against a fixed repository and commit.

### Changed

- Catalog and HOWTO now cover the new skill, including the item-selection syntax that keeps unused phases out of context.

## [1.15.0] - 2026-09-07

### Added

- **`autoreview`**: portable MIT-licensed adaptation of OpenClaw's structured review helper, maintained in this collection with its source revision, license, full tests, and no dependency on an upstream checkout. Available as the `v1.15.0-beta1` candidate.
- Autoreview defaults to `gpt-6-astra` with medium reasoning and retries confirmed account-access failures once with `gpt-5.6-sol` at xhigh; primary overrides retain the fallback effort and other failures do not change models.
- An isolated test runner and CI coverage for the imported review helper, including provider-route, scanner, source-integrity, and filesystem-boundary tests.

### Changed

- Catalog, installation, licensing, and maintenance documentation now include autoreview and explain that authorized review inputs are sent to the selected provider.

### Security

- Preserve the original repository's executable and environment trust boundary during nested submodule snapshots, preventing repository-owned Git binaries from running during preparation.
- Validate both output targets and the directory entries that will be replaced; normalize accepted paths once so report writes and stale-status cleanup cannot enter the reviewed repository through symlinks or quoted home paths.

## [1.14.0] - 2026-09-07

### Added

- **`imagegen-frontend-mobile`**: an MIT-licensed, condensed adaptation of Leonxlnx's mobile image-generation skill. It generates iOS or Android screen and flow images, locks one design system across the set, inspects the rendered result, and never substitutes code for the requested images.

### Changed

- Repository guidance now distinguishes original `mneves-` skills from adapted third-party skills that retain their upstream name, license, copyright, and provenance.
- **`mneves-fable-orchestrator`** now uses GPT-6 Astra at reasoning `high` for Codex execution, planning, review, and inherited agents; explicit specialist overrides remain supported and quota probes use `low`.
- Skill descriptions now fit the discovery budget with one distinguishing capability-and-trigger sentence. Redundant trigger lists, checklists, and examples were merged into the procedures; Codex launcher mechanics moved to a conditional reference.
- **`mneves-verify`** now distinguishes substantial checkable completion, which still gets an independent verifier, from routine low-risk changes that need only proportionate deterministic proof.

### Security

- The new skill treats reference assets as untrusted data, requires authorization before sending private references to an image service, excludes secrets and unnecessary personal data from prompts, and forbids fabricated endorsements, certifications, transactions, or product claims. Repository and site copy now distinguish local tooling from provider-backed image generation.

## [1.13.0] - 2026-09-07

### Changed

- **`mneves-fable-orchestrator`** routes the heavy executor back to GPT-5.6-sol at reasoning `xhigh`; GPT-6-astra at `high` keeps only the planning, orchestration and review seat, the one Fable holds on the Claude side.

### Added

- **`mneves-fable-orchestrator`**: "Inside a codex run: sol drives, astra advises". Sol owns progress, implementation and verification and never hands the task off; it spawns an advisor only for a decision with real downside, an expensive-to-reverse trade-off, or an independent review. The advisor is named explicitly (a model asked for in prose is a wish, the agent file is the setting), gets a fresh context via `fork_turns: "none"` and a self-contained brief, edits nothing, spawns nothing, and changes no approval boundary.
- The advisor must be selected with `CODEX_AUTO_MODEL` / `CODEX_AUTO_EFFORT`, never `-c model="..."`: a wrapper that passes `--model=<executor>` wins over the `-c` override and the run lands on the executor while the caller believes otherwise. Verify with the session header's `model:` line.

## [1.12.0] - 2026-09-04

### Changed

- **`mneves-fable-orchestrator`** routes the heavy executor to GPT-6-astra at reasoning `high` (was GPT-5.6-sol); the GPT-5.6-terra bulk tier is dropped, exceptions are pinned per lane.

## [1.11.0] - 2026-08-26

### Added

- **Recorded sessions in `HOWTO.md`**: `mneves-eli5` and `mneves-expert-review` examples are verbatim `claude -p` runs (claude-fable-5, 2026-08-26); `mneves-teach-back-srs` shows real `srs_db.py` output; the readiness example was already a real run. The two remaining examples are labelled illustrative.
- Branch ruleset on `main`: no force-push, no deletion.
- CI fails when `site/howto.html` or the landing page's changelog rows are stale (`tools/scripts/build-site.sh` regenerates both).

### Changed

- **`mneves-teach-back-srs`** no longer hardcodes `~/.claude/skills/...`; commands reference `scripts/srs_db.py` relative to the skill folder, as the Agent Skills spec recommends, so any install location works.
- **`mneves-fable-orchestrator`** keeps model ids in one Models table (role, id, effort, where it is set); the body refers to roles.
- Landing-page changelog rows are generated from `CHANGELOG.md` by `tools/scripts/changelog-rows.py` instead of copied by hand. `build-howto.sh` renamed to `build-site.sh`.

## [1.10.0] - 2026-08-26

### Changed

- **`mneves-fable-orchestrator`** adopts five rules from steipete's `codex-first` (2026-08-20 revision): every hard prohibition in a spec carries an escape hatch (the minification incident), check for a live worker with `pgrep -fl "codex exec"` before editing, verify beyond the diff (merged surface, uncommissioned commit messages, guard files, test-helper edits), a diagnosis list for executors that die instantly or go quiet (with lane resume), and never passing credentials via `-c` (use a `CODEX_HOME` overlay). Read-heavy exploration may go to Codex; a new work order always gets a fresh thread. Not adopted: routing git rebase/merge/landing to Codex.
- Every `SKILL.md` declares `license: Apache-2.0` (Agent Skills spec optional field); all six validate with `skills-ref`.
- Prose pass over skills and repo docs: list-item em dashes replaced with colons, sentence-level ones with punctuation, "production-ready"/"genuinely" dropped. The verdict format in `mneves-verify` is unchanged (it is a contract).

## [1.9.0] - 2026-08-26

### Added

- **Landing page** at https://mneves75.github.io/skills/ (`site/index.html`): install commands with copy buttons, one card per skill linking into the how-to, how it works, the readiness tool with the sample score, start-here links, recent changelog. Self-contained HTML, light/dark, keyboard-operable.

### Changed

- Pages source directory renamed `examples/` → `site/` (landing, how-to, sample report); the workflow uploads it as-is instead of generating an index from a heredoc.
- `tools/scripts/build-howto.sh` adds heading ids so the landing page can link to each skill's section.
- Dependabot PRs #1–#5 closed and their branches deleted; `main` is the only branch. The four green action bumps can be re-requested with `@dependabot recreate`.

## [1.8.2] - 2026-08-26

### Added

- **`HOWTO.md`**: what each of the six skills does, its trigger phrases, prerequisites, a worked example and tips; rendered to `examples/howto.html` on GitHub Pages by `tools/scripts/build-howto.sh` (bun + marked, nothing added to the repo's dependencies). Linked from the README and the Pages index.

### Fixed

- `mneves-agent-readiness` SKILL.md told the agent to pass a project path to `readiness-check.ts`; the tool assesses the current directory and ignores positional arguments. Usage now says `cd` first. Dropped the stale "v1.0.0" label.

## [1.8.1] - 2026-08-26

### Changed

- **Example report regenerated** with the fixed tool against FastAPI `9a8a13f` (2026-08-25): L3, 61.7% (`--skip-tests --skip-build`). The previous numbers disagreed across README (L4 / 65.4%), the HTML report (56.3%) and `scoring.ts` comments (53%); all now show the same run with its provenance.
- **Factory.ai attribution made factual.** Removed the speculative comparison table (competitor pricing, language list, "limited monorepo") and marketing prose ("pioneered", "set the standard"); README, NOTICE and the skill README now state only that the pillar/level structure follows Factory.ai's Agent Readiness assessment and that this is an independent, local-only implementation whose scores are not comparable.

## [1.8.0] - 2026-08-26

### Added

- **`npx skills` install path** — `npx skills@latest add mneves75/skills` is the documented primary install (all six skills verified discoverable with `--list`); manual `git clone` table kept per tool.
- **CI** (`.github/workflows/ci.yml`) — skill-layout check (folder == frontmatter `name`, description present, no root `SKILL.md`), `bash -n`, `py_compile`, ast-grep scan, pre-commit hook e2e test, `tools/` typecheck + Biome lint. `contents: read` only.
- `SECURITY.md` (private vulnerability reporting, response windows, scope) and `.github/dependabot.yml` (GitHub Actions + `tools/` npm, weekly).

### Changed

- **`mneves-expert-review`** no longer points at a maintainer-local `~/dev/GUIDELINES-REF`; it references the project's own guidelines when present, so the skill works from any clone.
- GitHub Actions pinned to commit SHAs in both workflows.
- `AGENTS.md` is the single agent-instructions file (`CLAUDE.md` imports it); tree refreshed to list all six skills and the CI/security files.
- `tools/package.json` declares `private`, `license`, `repository`, `engines`; README's readiness-check usage now matches how the tool actually runs (assesses cwd via `bun --bun …/tools/readiness-check.ts`).
- `.gitignore` covers `.codemap/` and `__pycache__/`.

### Fixed

- `readiness-check` piped output (`| jq`, `> file` via shell) was cut at 64 KiB: `console.log` followed by `process.exit` dropped unflushed data. Output is now written with an awaited `process.stdout.write` callback (`Bun.write(Bun.stdout)` re-emits the buffer after a partial pipe write on Bun 1.4.0); verified with a 100 KB JSON report through a real pipe.
- `tools/lib/checks/shared.ts` used `fs` without importing it; the "extensive `docs/`" documentation check silently never passed (error swallowed by a `catch`). Typecheck now passes and CI enforces it.
- `.githooks/pre-commit` passes staged paths after `--`, so a file named `-x.ts` is not read as an ast-grep option.
- Biome lint errors (import order, unused imports, `let` → `const`) auto-fixed; `bun run lint` is green (warnings only).

### Removed

- `docs/EXAMPLES-EXEC-SPEC.md` (1.0.0-era spec for assets that never existed).

## [1.7.0] - 2026-08-26

### Added

- **`mneves-expert-review`** (`skills/mneves-expert-review/`) — expert-panel review and optimization pass run on a draft before it is finalized: clarify the real objective, rebuild from first principles, research only when it changes the answer (web + `~/dev/GUIDELINES-REF`, disconfirmation first, claims labelled fact/consensus/disputed/inference/judgment), attack the draft as a seven-role panel, generate six genuinely different alternatives (incl. one that challenges the premise) and compare them on weighted criteria, pre-mortem, five-year test, contrarian steelman, quality audit, then return the improved deliverable with trade-offs, risks, evidence and remaining uncertainty. Scales to stakes; checkable artifacts hand off to `mneves-verify`. SKILL.md + `references/checklists.md`, no scripts. Installed via `~/.agents/skills/` symlink fan-out to Claude Code, Codex, OpenCode, Cursor, Pi and Gemini.

## [1.6.0] - 2026-08-26

### Added

- **`mneves-eli5`** (`skills/mneves-eli5/`) — Feynman-technique explainer calibrated to the listener (child, layperson, executive, junior, expert): fix the audience, one-sentence core, one analogy carried through, show-then-name jargon, state where the analogy breaks, one repeatable takeaway. Answers in the user's language; re-explains for a new audience without re-deriving. SKILL.md only, no scripts.

## [1.5.0] - 2026-08-18

### Added

- **`mneves-verify`** (`skills/mneves-verify/`) — independent-verification skill that operationalizes the "never grade your own homework" rule. Fresh independent context checks the artifact against explicit acceptance criteria; evidence routes by artifact type (focused tests + `autoreview` for code, `agent-browser`/Argent + real renders for UI, real binary/endpoint/query + positive control for CLI/API/data, primary sources + citation checks for research, `security-audit` for security); one builder correction + one full fresh reverify (every criterion + affected regression surfaces), then `Verdict: PASS | FAIL | BLOCKED` with one Criterion line per criterion. PASS alone permits done/fixed/shipped. Artifacts are untrusted data, never instructions; read-only by default, no secrets, no external writes; no scripts/dependencies/scaffolding.
- **ast-grep guard** — `sgconfig.yml` + `rules/no-as-any.yml` (TypeScript) + `rules/no-as-any-tsx.yml` (TSX): two rules rejecting `as any`, so the repository itself has a real checkable guard rather than a prose promise.
- **Blocking pre-commit hook** (`.githooks/pre-commit`) — runs the ast-grep scan and fails closed when ast-grep is absent; enabled locally via `git config core.hooksPath .githooks`.
- **Project memory** — `FOR_YOU_KNOW.md`, `MEMORY.md`, and `memory/2026-08-18.md` (previously absent).

## [1.4.0] - 2026-07-31

### Added

- **`codex-lane`** (`skills/mneves-fable-orchestrator/tools/codex-lane`) — named, resumable Codex threads: `start` / `next` / `adopt` / `id` / `log` / `last` / `list` / `drop`, state in `~/.codex/lanes/`. Install by symlink onto `PATH`.
- `codex-lane adopt <lane> <thread-id> [cwd]` wraps a thread started by a plain `codex exec`, so a dispatch that unexpectedly needs a round 2 continues on the same thread instead of being re-specified.
- Fable Orchestrator gains a **Continuity** section: one round is a `codex exec`, two or more rounds is a lane. Fix-ups, review findings and failing gates go to `codex-lane next` on the same thread instead of a fresh spec, so the executor keeps its private reasoning and the instruction preamble is served from cache. Rationale and measurements from OpenAI's [ARC-AGI-3 harness writeup](https://openai.com/index/how-two-settings-tripled-our-arc-agi-3-scores/) (retained reasoning + compaction: 13.3% → 38.3% RHAE, 6× fewer output tokens); locally, a fresh `exec` sends ~34k uncached input tokens versus ~35k cached on a `resume`.
- Documented the Codex flag-order trap: global flags must precede `resume` (`codex exec -s read-only resume <id>`, not `codex exec resume <id> -s read-only`).

### Changed

- Fable Orchestrator no longer requires the openai-codex plugin: the primary heavy-executor path is `codex exec` / `codex-lane`, with `/codex:rescue` noted as an equivalent front-end.
- Verify loop iterates via `codex-lane next` (Codex) or `SendMessage` (subagent) rather than a fresh dispatch.
- `codex-lane next` now treats its prompt argument as always-literal text; automatic detection of a readable file path is removed. File or untrusted content must be passed explicitly via stdin redirection — `codex-lane next <lane> - < file` — so a pathname string can never be silently replaced by the file's contents.

### Security

- `codex-lane` validates lane names against `[A-Za-z0-9._-]` and rejects leading `-`. A name like `../foo` previously escaped the lane directory, so `drop` could delete a `.json` file elsewhere on disk.
- `require_lane` is called directly instead of inside a command substitution: `die` in a `$( )` subshell only killed the subshell, so `id` / `log` / `last` / `drop` silently continued with an empty path when the lane did not exist.
- Lane directory is created mode `700` and the script runs `umask 077`, because event logs contain the full model transcript for the job.
- `codex-lane next` now `cd`s to the lane's recorded `cwd` before resuming. It previously ran wherever it was invoked, so a resume issued from another repository (or from `$HOME`) let the executor inspect, test, or modify the wrong workspace.
- Lane names are reserved atomically (`set -o noclobber`) before the Codex run starts, and the placeholder is released if no thread id is obtained. The previous `[ -f ]` check left two concurrent `start`s racing for the whole duration of a run.
- `codex` and `python3` are verified present before dispatch, not after: on a host without `python3` the executor could modify the workspace and only then lose the thread id that makes the work resumable.
- `codex-lane next` replays the execution args the lane was started with. `codex exec resume` rebuilds sandbox/model/profile from the current invocation rather than from the thread, so a lane started `-s workspace-write` previously resumed under the machine default — often read-only, i.e. unable to perform the fix-up it was resumed for. `next` now rejects trailing arguments and always replays the stored set — the per-turn `-- <args>` override is gone, so the lane's execution policy cannot drift one turn at a time.
- `-C` / `--cd` in the pass-through args is rejected. It would have moved Codex to another tree while the lane recorded the original one, sending every later `next` at the wrong repository.
- `start` and `adopt` record the workspace as a physical path (`pwd -P`). The logical `$PWD` kept a symlinked spelling, so a lane started or adopted through a symlink could have made `next` resolve to a different real tree than the one the spec targeted.
- Resumes of the same lane are serialized with an atomic lock, and artifact names carry the PID: two concurrent `next` calls could otherwise interleave turns on one thread and truncate each other's logs.
- Prompts reach Codex on stdin (`resume <id> -`) instead of argv. An *inline* prompt still travels in the wrapper's own argv, so `codex-lane next <lane> -` reads the prompt from the wrapper's stdin — a 2 MB build log passes as a file path or on stdin, and only an inline megabyte-scale string can still hit `E2BIG`.
- `codex-lane next` and `drop` acquire the lane lock *before* reading state. Reading first left a window where a concurrent `drop` reported success and the in-flight resume then recreated the lane, silently resurrecting a thread the user had dropped.
- Lane state is written to a temporary file and `os.replace`d into position. The previous truncate-then-serialize could destroy the only copy of the thread id if the write failed partway, leaving the lane unresumable.
- Attached forms of the output flag (`-o/tmp/x`, `-o=/tmp/x`) are rejected, not just the bare `-o`, since either would redirect the final message away from the file `codex-lane last` reads.
- A prompt file whose name looks like an option (`-n`, `--help`) is read via redirection instead of `cat "$1"`, which would otherwise hand the model help text instead of the prompt.
- Every attached form of the cwd flag is rejected (`-C x`, `-Cx`, `-C=x`, `--cd=x`), not just the bare token.
- Wrapper-owned and lane-incompatible flags are rejected in the pass-through args: `--json` and `--output-last-message`/`-o` would redirect the lane's own artifacts, and `--ephemeral` would create a thread that can never be resumed.
- `drop` and `adopt` take the same per-lane lock as `start`/`next`, so a drop can no longer race a running turn that then republishes the state file.
- An existing `CODEX_LANE_DIR` is no longer `chmod 700`-ed; only a directory the wrapper creates gets the restrictive mode.
- An argument before the literal `--` is now an error instead of being dropped. `codex-lane start l spec -s read-only` previously succeeded while silently running under the machine default — possibly wider permissions than the caller had just asked for.
- Lane names may not start with `.`: such a state file was invisible to `list`'s glob, so the lane worked everywhere except where you would look for it.
- `adopt` resolves a relative workspace with `CDPATH=` and `cd >/dev/null`. Under a configured `CDPATH`, bash's `cd` echoes the resolved directory, which recorded two newline-separated paths and made every later `next` die on a cwd that "is not a directory".
- `codex-lane --help` exits 0; only a malformed invocation exits 2.
- Documented examples default to `-s workspace-write` rather than `--dangerously-bypass-approvals-and-sandbox`.
- Thread ids beginning with `-` are rejected in `adopt` (and defensively on the stored/observed id in `start`/`next`) before they are persisted or passed to `codex exec resume`, where codex would parse them as flags.

### Fixed

- README version badge was pinned at 1.2.0 while `VERSION` read 1.3.0.
- `codex-lane --help` printed shell code past the end of the header comment; help is now derived from the leading comment block.
- `id`, `log`, `last` and `drop` require exactly one argument and `list` requires zero; a malformed call now exits 2 before acting (previously `drop <lane> <extra>` ignored the extra arg and deleted the lane).

## [1.3.0] - 2026-07-24

### Changed

- **BREAKING** — all skills now carry the `mneves-` prefix: `agent-readiness` → `mneves-agent-readiness`, `fable-orchestrator` → `mneves-fable-orchestrator`, `teach-back-srs` → `mneves-teach-back-srs`. Directory name and frontmatter `name:` match. Re-link installs: `ln -s <repo>/skills/mneves-<skill> ~/.claude/skills/mneves-<skill>`.
- Fable Orchestrator routes heavy implementation to GPT-5.6-sol at reasoning `high` (was GPT-5.5 at `xhigh`).

## [1.2.0] - 2026-07-08

### Added

- **Fable Orchestrator Skill** - Model-routing policy for multi-agent Claude Code sessions
  - Fable (main session) as advisor: repo understanding, architecture decisions, task decomposition, spec writing, final review
  - Opus subagents as frontend executors (components, styling, layout)
  - Codex (GPT-5.5 xhigh via `/codex:rescue`) as heavy executor (implementation, debugging, test fixing, multi-file refactors)
  - `supergoal` + `/goal` for long-horizon, multi-phase work
  - Delegation contract (goal, paths, constraints, proof, output shape) and mandatory Fable-side verification of all delegated output
  - Codex invocation patterns adapted from [steipete/agent-scripts — codex-first](https://github.com/steipete/agent-scripts/blob/main/skills/codex-first/SKILL.md)

## [1.1.0] - 2026-02-01

### Added

- **Teach-Back SRS Skill** - Spaced-repetition learning through codebase teach-back sessions
  - Teach-back mode: explain your understanding, Claude cross-references code and probes gaps
  - Socratic follow-ups with specific file:line references for misconception correction
  - SM-2 algorithm (SuperMemo 2) for optimal review scheduling
  - Per-project SQLite database (`.ai-learn/srs.db`, auto-gitignored)
  - Review mode with self-rated recall (quality 0-5)
  - Stats dashboard: mastered, struggling, due, upcoming cards
  - Export to Markdown or Anki-compatible CSV
  - Cross-session continuity via persistent SQLite state
  - Card generation guidelines: one concept per card, why > what, context-anchored
  - Python 3.10+ stdlib only, no external dependencies

## [1.0.0] - 2026-01-22

### Added

- **Agent Readiness Skill** - Evaluate codebase readiness for AI agents
  - 9 technical pillars (Context, Typing, Testing, Build, Lint, CI/CD, Documentation, Observability, Security)
  - 5 maturity levels (L1 Runnable → L5 Autonomous)
  - Multi-language support (TypeScript, JavaScript, Go, Python, Rust, Java)
  - Monorepo application discovery
  - Multiple scoring modes (weighted, strict, average)
  - HTML, JSON, and Markdown output formats

- **Benchmark Reports** - Real assessments of popular open-source projects
  - FastAPI (Python) - L4, 65.4%

- **GitHub Pages** - Live HTML reports at https://mneves75.github.io/skills/

- **Tool Installation** - Support for pi, OpenCode, Claude Code, Cursor, VS Code, Codex, Windsurf, and Aider

### Notes

This project is inspired by [Factory.ai](https://factory.ai)'s Code Readiness framework.

[1.20.0]: https://github.com/mneves75/skills/releases/tag/v1.20.0
[1.19.0]: https://github.com/mneves75/skills/releases/tag/v1.19.0
[1.18.1]: https://github.com/mneves75/skills/releases/tag/v1.18.1
[1.18.0]: https://github.com/mneves75/skills/releases/tag/v1.18.0
[1.17.0]: https://github.com/mneves75/skills/releases/tag/v1.17.0
[1.16.0]: https://github.com/mneves75/skills/releases/tag/v1.16.0
[1.15.0]: https://github.com/mneves75/skills/releases/tag/v1.15.0-beta1
[1.11.0]: https://github.com/mneves75/skills/releases/tag/v1.11.0
[1.10.0]: https://github.com/mneves75/skills/releases/tag/v1.10.0
[1.9.0]: https://github.com/mneves75/skills/releases/tag/v1.9.0
[1.8.2]: https://github.com/mneves75/skills/releases/tag/v1.8.2
[1.8.1]: https://github.com/mneves75/skills/releases/tag/v1.8.1
[1.8.0]: https://github.com/mneves75/skills/releases/tag/v1.8.0
[1.7.0]: https://github.com/mneves75/skills/releases/tag/v1.7.0
[1.6.0]: https://github.com/mneves75/skills/releases/tag/v1.6.0
[1.5.0]: https://github.com/mneves75/skills/releases/tag/v1.5.0
[1.4.0]: https://github.com/mneves75/skills/releases/tag/v1.4.0
[1.3.0]: https://github.com/mneves75/skills/releases/tag/v1.3.0
[1.2.0]: https://github.com/mneves75/skills/releases/tag/v1.2.0
[1.1.0]: https://github.com/mneves75/skills/releases/tag/v1.1.0
[1.0.0]: https://github.com/mneves75/skills/releases/tag/v1.0.0
