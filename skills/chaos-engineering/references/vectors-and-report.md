# Vector catalog, triage, and report template

Detailed reference for `chaos-engineering`. All vectors are executed strictly locally with
synthetic data and mocks/fakes — never against staging, production, or partner APIs.

## 8-category vector catalog

Select only the vectors that apply to the touched surface and prioritize by
`impact × probability`.

| Vector | What to try | Concrete examples |
|---|---|---|
| Boundaries | Extreme, empty, and calendar limits | `0`, negative numbers, `MAX_SAFE_INTEGER`, empty / 1 / `N+1` items, leap day (`Feb 29`), DST/timezone rollover |
| Nulls & absence | Missing or partial shapes | Omitted optional field, `null` vs `undefined`, empty object `{}`, missing API field, empty string vs whitespace |
| Broken money / math | Precision and domain arithmetic | Cent rounding, installment sums != total, negative price/qty, discount `> 100%`, `0.1 + 0.2`, division by zero, `NaN` / `Infinity` |
| Hostile dependencies | Simulated upstream failures | HTTP `500` / `429` / timeout / truncated JSON, cache unavailable, DB deadlock or lock timeout, job crash mid-flight |
| Concurrency & idempotency | Duplicate and racing work | Same request submitted twice rapidly, duplicate webhook delivery, reprocessed queue job, cron-vs-request race |
| Hostile payloads | Unexpected encodings and inputs | Emoji / multi-byte Unicode / RTL text, 10k-char strings, injection strings, HTML in free text, numeric string (`"42"`) instead of number |
| Unexpected / impossible state | Out-of-domain transitions | Enum outside declared set, orphaned foreign key, expired session, terminal-to-active transition, corrupt persisted payload |
| Contract violations | Upstream/downstream shape drift | Type flip (string vs object), unknown enum value, extra undocumented field, empty page 2 with non-null cursor |

## Severity table (anchored to Domain criticality)

Read the repository's `## Domain criticality` section when present (`AGENTS.md`, `CLAUDE.md`,
`GUIDELINES.md`, or readiness docs). Without one, state your assumed criticality explicitly in
the report.

| Severity | Criteria |
|---|---|
| `critical` | Violates or corrupts what Domain criticality defines as sacred (for example money/billing, tenant isolation, customer PII, durable audit records, safety invariants) |
| `high` | Crashes a primary flow or violates a stated acceptance criterion / public contract |
| `medium` | Mishandled edge case, partial failure, or degraded error handling outside the sacred path |
| `low` | Minor robustness gap or cosmetic inconsistency under rare input |

**Defense-lawyer downgrade (`contestable`):** before finalizing any `KILLED` finding, test
whether a spec, contract, guideline, or intentional caller comment justifies the behavior. If
a plausible reading says it is intended, mark the finding `contestable` and present both the
adversarial reading and the defense reading.

## Arsenal destination matrix

| Classification | Situation | Disposition |
|---|---|---|
| `SURVIVED` (gap) | No existing test covered this behavior | **Promote** as a permanent regression test |
| `SURVIVED` (redundant) | Existing tests already cover the same behavior | **Discard** (avoid test bloat) |
| `KILLED` | Unmerged change or open PR | **Keep enabled (unskipped)** to block merge as the fix's acceptance test; pair with minimal repro and owner/finding note |
| `KILLED` | Already-landed code (default branch) | **Do not break the default branch silently.** Put repro on a dedicated follow-up branch or ticket; commit a skipped repro (`// CHAOS: <ticket>`) only when explicitly authorized and permitted by the repository's test-weakening / PR-evidence policy, with explicit disclosure |
| `INCONCLUSIVE` | Bad mock, flake, or env artifact after 2 fix tries | **Discard** from the test suite; record as a note in the report |

## Chaos report template

Use this structure for the session report (and for an optional local report file when
requested):

```markdown
# Chaos Report — <target>

- **Target & revision:** <PR / branch diff / commit range / scoped paths> @ <SHA>
- **Baseline:** `<command>` → <result> (<executed count>)
- **Domain criticality:** <source doc path, or "assumed: ...">
- **Rounds:** <n>/3 · **Attacks:** <total> · `KILLED` <k> · `SURVIVED` <s> · `INCONCLUSIVE` <i> · unexecuted <u> · promoted <p>
- **Verdict:** `found-bugs` | `passed` | `incomplete` (`found-bugs` takes precedence; any unexecuted intended in-scope attack or zero conclusive checks → `incomplete`; `passed` requires full in-scope execution and zero unresolved `KILLED`)

## KILLED (findings, by severity)

1. `<severity>` [optional: `contestable`] — **<short hypothesis>** — vector: <category> · location: `<file:line>`
   - **Minimal repro:** <smallest hostile input>
   - **Expected vs observed:** <expected> vs <observed>
   - **Defense-lawyer check:** <why no intentional reading applies, or both readings if contestable>
   - **Test:** `<test-path>` (<kept unskipped / follow-up branch / authorized skip + ticket>)

## SURVIVED

- <vector>: <concise summary of attacks that passed and whether promoted or discarded as redundant>

## INCONCLUSIVE

- <attack>: <artifact reason after 2 fix tries; excluded from pass/fail counts>

## Out-of-scope vectors

- <vector>: <one-line reason skipped>

## Arsenal disposition

- Files written/kept: <paths> · promoted: <p> · discarded: <d> · production files edited: none
- Evidence limits: <what mocks did not prove, skipped live/runtime checks>
- Next step: <separate fix task / ticket link / ready for review>
```
