# Plan 009: Improve and code-review hardening (`v3.0.3`)

- **Base commit**: `9d19638` (`v3.0.2`)
- **Status**: Selected and implemented in `v3.0.3` (deferred and direction items tracked below)
- **Verification**: `cccc 1.8.0` before/after measurements on all changed supported source files; `mneves-prune-tests` audit found zero valid prune candidates across the repository (all retained guards/planted controls documented).

## Implemented in `v3.0.3`

| ID | Summary | Files |
|---|---|---|
| CORRECTNESS-01 / 02 / TECH-DEBT-01 | Shared `eval_cli.py`; ignore only `item.type == "error"` with `severity == "warning"`; add `-c project_doc_max_bytes=0` in `routing-eval.py`; preserve Claude stdout/stderr on bad JSON/timeout | `tools/scripts/eval_cli.py`, `routing-eval.py`, `catalog-eval.py`, tests, `ci.yml` |
| CORRECTNESS-03 (safe subset) | Add `bun.lock` to TS `reproducible-builds`, `.c8rc.json` to TS `test-coverage`, and skip vendored/hidden dirs in TS `tests-exist` via `hasMatchingFile` | `tools/lib/adapters/{base,typescript}.ts`, `source-checks.test.ts` |
| CORRECTNESS-04 | Quote/comment/bracket-aware TOML parsing for multiline arrays and inline tables; allow dotted PEP 508 names | `tools/lib/readiness/deps/{pyproject,cargo-toml}.ts`, tests |
| CORRECTNESS-05 | Single-line `require (...)` in `go.mod`; blank/comment handling in `pnpm-workspace.yaml`; section-scoped global `members` parsing in `Cargo.toml` | `tools/lib/readiness/deps/go-mod.ts`, `go-mod.test.ts`, `tools/lib/app-discovery.ts`, `app-discovery.test.ts` |
| TEST-01 | Relax tight wall-clock ceilings, add explicit timeouts, and scrub ambient `RUSTC_WRAPPER` in flaky `tools/` Bun tests | `tools/lib/checks/shared.test.ts`, `tools/readiness-check.test.ts`, `tools/lib/command.test.ts` |
| BUG-01 / DEBT-01 | Stage OAuth/default ADC credentials + `AGY_CLI_DISABLE_AUTO_UPDATE=true`, split `_validate_and_write_reply`, align `finish:DONE` and case-insensitive denial check, add fake-`agy` test suite | `skills/council/scripts/agy_member.py`, `skills/council/tests/test_agy_member.py`, `ci.yml`, `AGENTS.md` |
| BUG-02 | Guard empty attack windows in `check_sync.py`, empty tracks in `music.py`, and `-inf`/unmatched `ebur128` output in `loudness.py` | `skills/mneves-motion-film/scripts/{check_sync,music,loudness}.py`, `tests/test_pipeline.py` |
| BUG-03 | Move `PRAGMA journal_mode=WAL` to `init_db()` and close `sqlite3` connections in `finally` across `srs_db.py` | `skills/mneves-teach-back-srs/scripts/srs_db.py`, `tests/test_srs_db.py` |
| DX-01 | Fall back to `tools/node_modules/.bin/ast-grep` in `.githooks/pre-commit`; report and wire `core.hooksPath=.githooks` in `init.sh` | `.githooks/pre-commit`, `.githooks/pre-commit.test`, `tools/scripts/init.sh` |
| PERF-01 | Batch `marked` Markdown link extraction into a single `bun -e` invocation per `check_repo` run | `tools/scripts/check-catalog-hygiene.py` |
| DOCS-01..05 + Code-Review | Add `mneves-bot-mncode-bridge` row to `HOWTO.md`; update `PRODUCT.md` (`twenty-three` -> `twenty-six`), `plans/README.md`, `MEMORY.md`, `skills/autoreview/SKILL.md`, `docs/readiness/ledger.md` (`v3.0.2` fold); replace `"flagship role"` with `"heavy executor, planner, or reviewer"` and deduplicate `SKILL.md` (`routing-eval` rev 20) | `HOWTO.md`, `PRODUCT.md`, `plans/README.md`, `MEMORY.md`, `skills/autoreview/SKILL.md`, `skills/mneves-fable-orchestrator/SKILL.md`, `docs/usage-efficiency.md`, `docs/readiness/ledger.md`, `tools/routing-eval/cases.json`, `docs/specs/routing-eval/progress.md`, `site/` |

## Completed in `v3.1.0`

| ID | Summary | Files |
|---|---|---|
| CORRECTNESS-03 (full consolidation) | Deleted 35 dead unregistered runner keys across `typescript.ts`, `python.ts`, `go.ts`, and `shared.ts` | `tools/lib/adapters/{typescript,python,go}.ts`, `tools/lib/checks/shared.ts` |
| CORRECTNESS-06 | Replaced remaining `grep -r`/`find`/`ls` shell calls across all 5 adapters and `shared.ts` with `base.ts` helpers (`countSourceMatches`, `hasSourceMatch`, `hasWorkflowMatch`) and `fs.promises.readdir` | `tools/lib/adapters/*.ts`, `tools/lib/checks/shared.ts` |
| PERF-02 | Added `getContextDependencies` (`ctx.depsCache`) memoization and bounded-concurrency (6) order-preserving `CheckRegistry.runAllChecks` | `tools/lib/check-registry.ts`, `tools/lib/readiness/deps/index.ts`, `tools/lib/checks/shared.ts` |
| PERF-03 | Added pinned `actions/cache@v5.1.0` (`caa29612...`) caches for Bun, `skills-ref` pip, and verified `cccc`, plus `xargs -P4` parallel `agentskills validate` | `.github/workflows/ci.yml` |
| DX-02 / DX-03 | Added `tools/scripts/check-all.sh`; upgraded `tools/biome.json` to `2.6.12` `preset: "recommended"` + formatting checks (excluding frozen eval JSON dirs); bumped `marked` to `18.4.4` (PR #112) | `tools/scripts/check-all.sh`, `tools/biome.json`, `tools/package.json`, `tools/bun.lock`, `tools/**/*.ts` |
| TEST-02 / TEST-03 | Added targeted `cccc > 5` / regex suites (`scoring`, `language-detection`, `cli`, `package-json`, `frontmatter`) and regression tests for `--static-only`, symlinks, 4 MiB cap, concurrency/memoization, parity runners, bidi stripping, and SRS perms | `tools/lib/*.test.ts`, `tools/scripts/frontmatter.test.py`, `skills/*/tests/*.py` |
| DIR-01 | Added `--static-only` / `--no-exec` zero-subprocess mode and Rust/Java adapter parity (`no-deprecated-deps` kept unimplemented) | `tools/readiness-check.ts`, `tools/lib/adapters/{rust,java}.ts`, `skills/mneves-agent-readiness/SKILL.md`, `HOWTO.md` |
| DIR-02 (root `openai.yaml`) | Added `allow_implicit_invocation: false` to `skills/full-stop/agents/openai.yaml` and created `skills/mneves-ship-deploy/agents/openai.yaml` | `skills/{full-stop,mneves-ship-deploy}/agents/openai.yaml` |
| Audit Hardening (`NV-2`, `H-1`, `H-12`) | Base-commit `pr-evidence` script/policy checkout; `pstack` `bun audit` + Dependabot Bun/pip entries; `document.html` CSP | `.github/workflows/ci.yml`, `.github/dependabot.yml`, `skills/mneves-render/assets/document.html` |
| Audit Hardening (`H-5`, `H-6`, `H-7`, `H-11`) | `O_NOFOLLOW` output/notes writes; 4 MiB `runCommand` stream cap; Unicode bidi stripping in `pr-wait`; SRS symlink refusal + atomic `0600` creation and `0700` dir | `tools/readiness-check.ts`, `tools/lib/command.ts`, `skills/babysit-pr/scripts/pr-wait`, `skills/mneves-teach-back-srs/scripts/srs_db.py` |

## Still Deferred / Open After `v3.1.0`

- **DEPS-01 (`pillow==13.0.0`)**: `GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940` still has no patched PyPI release as of `2026-12-26` (CI-only WeasyPrint render job, no `ImageMath` usage). Dependabot pip coverage for `/.github/requirements` is now configured (note: `render-starters.txt` does not end with `requirements.txt`, so Dependabot may require renaming the file if automatic pip bumps are desired later).
- **DEPS-02 (`collections/pstack` `"latest"` devDeps)**: upstream `michael-denyer/pstack-claude` no longer serves pinned commit `521e1036b99043862fb5d72f54865380259f616d` (`upload-pack: not our ref`), so `sync-pstack.sh` could not regenerate `collections/pstack/skills/` safely; `bun.lock` continues to lock `bun-types@1.3.14` and `typescript@7.0.2`, and CI now runs `bun audit`.
- **DIR-02 (remaining pstack patches)**: the 15 vendored `collections/pstack` adaptation items tracked in `docs/specs/mneves-mode-router/skill-dispositions.md` remain deferred until the upstream pin is refreshed.
- **DIR-03**: review the 27 standing waivers before `2027-01-25` and evaluate `mneves-mode` v3's 30-day falsifier (`2026-12-27`).
- **Ledger row refresh**: `## Recorded controls` in `docs/readiness/ledger.md` still retains `1.51.3` row citations (`WAIVED 26`) while `Binding run` and `## Gate history` track the 27 current waivers (`IA-C3` included). Refreshing every per-control row requires a full per-control reassessment record, not a cosmetic date edit.
