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

## Deferred / Not Done in `v3.0.3`

- **CORRECTNESS-03 (full adapter consolidation)**: wiring/removing the remaining unregistered runner keys across `typescript.ts`, `python.ts`, and `go.ts` changes readiness scoring across existing repositories; requires dedicated scoring-impact design and fixtures.
- **CORRECTNESS-06 (remaining adapters)**: migrating raw `find`/`grep -r` shell checks in `rust.ts`, `java.ts`, and `go.ts` to `base.ts` helpers.
- **PERF-02**: memoizing `parseDependencies` per app and bounded-parallel check execution in `tools/lib/check-registry.ts`.
- **PERF-03**: GitHub Actions caching for Bun, pip, `cccc`, and parallelized `agentskills validate` in `.github/workflows/ci.yml`.
- **DEPS-01**: `pillow==13.0.0` (`GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940`) still has no patched PyPI release as of 2026-12-24 (CI-only WeasyPrint render job, no `ImageMath` usage); adding `pip` Dependabot coverage for `.github/requirements/` remains open.
- **DEPS-02**: pinning `"latest"` devDependencies in `collections/pstack/skills/poteto-mode/scripts/package.json` via `collections/pstack/adaptations/` + `sync-pstack.sh`.
- **DX-02 / DX-03**: unified local gate runner (`Makefile`/`check-all.sh`) and enabling Biome `recommended` + formatter check.
- **TEST-02 / TEST-03**: broader fixture coverage for `scoring.ts`, `language-detection.ts`, `cli.ts`, `package-json.ts`, `frontmatter.py`, and high-complexity adapter checks (`cccc > 5`).
- **Ledger row refresh**: `## Recorded controls` in `docs/readiness/ledger.md` still retains `1.51.3` row citations (`WAIVED 26`) while `Binding run` and `## Gate history` track the 27 current waivers (`IA-C3` included). Refreshing every per-control row requires a full per-control reassessment record, not a cosmetic date edit.
- **Direction options (owner choice)**:
  - **DIR-01**: Complete Rust/Java adapter parity and add `--static-only` / `--no-exec` mode to `tools/readiness-check.sh`.
  - **DIR-02**: Close the 15 remaining `collections/pstack` adaptation and disposition items tracked in `docs/specs/mneves-mode-router/skill-dispositions.md`.
  - **DIR-03**: Review the 27 standing waivers / 4 `FAIL` rows before `2027-01-25` and evaluate `mneves-mode` v3's 30-day falsifier (`2026-12-27`).
