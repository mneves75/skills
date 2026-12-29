# Diagnostic worksheets and report template

Worksheets and consolidated report format referenced from `../SKILL.md`.

## 1. Domain diagnostic worksheets

### A. Application and infrastructure performance

| Signal | What to measure (synthetic, small vs large volume) | Common waste |
|---|---|---|
| Startup | Cold/warm boot, CLI startup, first request or frame | Eager imports, sync I/O on startup, uncached init |
| Rendering / UX | Frame drops, jank, long tasks, layout shifts | Unvirtualized large lists, redundant rerenders |
| Compute & memory | CPU time, peak RSS, allocation churn, GC pauses | Quadratic loops, repeated parsing, unbounded buffers |
| Network & payload | Bundle/asset bytes, request waterfall, compression | Oversized deps, duplicate fetches, missing caching headers |
| Logging & background | Hot-path log bytes, timers, queues, workers | Verbose loop logging, unbatched telemetry, retry storms |
| Idle work | Idle CPU/RAM, polling, scheduled jobs, preview envs | Always-on staging/cron jobs running with zero demand |

### B. Database and API cost / efficiency

Measure **calls**, **rows read/written**, and **bytes transferred** per request or job.

| Area | Check | Required equivalence invariant |
|---|---|---|
| Query shape | N+1 loops, repeated queries, `SELECT *`, wide JSON payloads | Identical result fields, types, and null semantics |
| Indexes & scans | Non-executing `EXPLAIN` or existing query plans; run `EXPLAIN ANALYZE` only on an explicitly authorized, disposable local database with no live connections or external side effects and strictly on proven side-effect-free `SELECT` reads (otherwise report `BLOCKED`) | No dropped uniqueness/constraint semantics; weigh write amplification |
| Pagination & limits | Missing `LIMIT`, deep `OFFSET` scans, unbounded list endpoints | Stable unique sort order and deterministic keyset/cursor boundaries |
| Batching | Per-row inserts/updates/API calls | Preserve atomicity, partial-failure handling, and idempotency keys |
| Caching | Hit rate, TTL, key design, write invalidation | Tenant/user isolation in cache keys, defined staleness bounds, outage fallback |
| Concurrency | Pool saturation, lock waits, p95/p99 under concurrent requests | Preserve transaction isolation and ordering guarantees |

### C. CI critical path and runner cost

Break down the last 30 accessible days (flag incomplete windows):

| Stage | Queue wait | Wall time | Compute minutes | Cache hit? | Redundant across jobs? | Mandatory control? |
|---|---|---|---|---|---|---|
| Checkout / install | | | | | | |
| Build / codegen | | | | | | |
| Lint / typecheck | | | | | | |
| Tests / shards | | | | | | |
| Security / audit | | | | | | |
| Artifacts / deploy prep | | | | | | |

Rules:
- Map the longest serial chain (critical path), not just total job duration.
- Verify cache keys stay valid and isolated (no stale/cross-branch poisoning).
- Check path filters only where skipping cannot miss a transitive dependency or required gate.
- Never recommend removing or weakening mandatory security, type, lint, or test checks.
- Label runner-time estimates as **projections** until observed on real CI runs.

## 2. Benchmark and telemetry validity worksheet

Record before quoting any number:

- **Host state:** machine/CPU cores, RAM, disk free, load average (`uptime` / `nproc` or `sysctl`), concurrent processes confirmed clear (one heavy benchmark per machine at a time).
- **Limiter profiling (separate non-reported run):**
  - Node/Bun: `--cpu-prof` / heap snapshot
  - Python: `py-spy` / `cProfile` / `tracemalloc`
  - Go: `pprof`
  - Rust/native: `perf` / Instruments
  - DB: non-executing `EXPLAIN` / read-only query stats (restrict `EXPLAIN ANALYZE` to proven side-effect-free `SELECT` reads on an authorized disposable local database)
  - Network/I/O: request waterfalls, byte counters, syscall/I/O wait
- **Amdahl share check:** `max_e2e_speedup = 1 / ((1 - s) + s / k)` where `s` is the changed step's share of total end-to-end time and `k` is the step speedup.
- **Alternated repeats:** interleave base (`A`) and candidate (`B`) as `A, B, A, B, ...` (>= 5 runs per side for comparative claims) so warmup, lazy init, and drift favor neither.
- **Work & error verification:** count non-2xx/exceptions/timeouts/retries, confirm assertions/checksums match expected output, and ensure lazy generators/promises were consumed inside the timed window.
- **Flakiness repeat-budget log:**

| Run # | Revision | Command / Env | Duration | Per-test result | Exit code | Classification |
|---|---|---|---|---|---|---|
| | | | | | | `infra-block` / `reproducible` / `flake` / `pass` |

Freeze the repeat budget before starting; report `INCONCLUSIVE` if the budget expires without
reproducing or isolating the cause.

## 3. Consolidated report template

```markdown
# Performance, Cost & CI Audit — <repo> @ <full SHA>

- **Mode:** strictly read-only (no tracked files edited, no tests pruned, no PR opened)
- **Date / Host:** <date> · <hardware/load summary>
- **Telemetry window:** <YYYY-MM-DD..YYYY-MM-DD or unavailable; note incomplete windows>
- **Coverage:** <inspected paths, manifests, workflows, DB schemas>
- **Not covered / blocked:** <missing access, unrun environments, skipped benchmarks>

## Findings (ordered by largest confirmed gain and lowest risk)

| # | Domain | Status | Evidence | Baseline -> After | Monthly $ impact | Equivalence check | Risk / side effects |
|---|---|---|---|---|---|---|---|
| 1 | `db-api` | `measured` / `proposal` / `projection` | `path:line` / plan | median, range, peak (n runs) | verified $ or `N/A — missing billing data` | ordering/isolation/pagination preserved | `low` / `medium` / `high`; ... |

*Note: Do not sum overlapping gains. If implemented later, re-measure the combined final change set.*

## Wall time vs compute minutes & failure classification
- **CI critical path:** <serial chain, wall vs compute minutes>
- **Failure breakdown:** `<n>` infra blocks · `<n>` reproducible · `<n>` suspected flakes (budget: `<k>`, status)

## Discarded hypotheses
- <hypothesis> — <reason discarded: noise, Chesterton's-fence mechanism, failed equivalence, physical limit>

## Reproduction commands (sanitized placeholders; read-only / isolated scratch)
- `<exact command>`

## Rollback / reversal notes per recommendation
- **#<id>:** <how to undo if adopted later>
```
