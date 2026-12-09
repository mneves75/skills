# 0001: Delta Deploy Gate in `mneves-security`

Status: accepted (2.4.0, 2026-12-09)

## Context

The deploy gate audited the whole first-party source, all twelve areas and every launch
control, before every dev, staging and production deploy. Profiling real deploy sessions
(`docs/specs/deploy-performance/progress.md`) showed that the deploy commands themselves take
minutes; the rest of a release window is model time, repeated checks and gate retries. The
profiler does not measure audit time separately; the case for this decision is that a full audit
re-reads source a recent accepted audit already covered.

## Decision

A candidate may run a fail-closed **Delta Deploy Gate** instead of a full audit when all of
the conditions in `skills/mneves-security/references/deploy-gate.md` hold:

- the base is a `PASS`/`WAIVED` record at an ancestor commit, under 90 days old, whose
  `<target>.md` states `audit_mode: full` (for a production delta, a production base whose
  independent acceptance passed);
- the diff resolves cleanly;
- broad trust-boundary changes escalate to a full audit, and localized ones are audited in
  full with every caller;
- open rows are reassessed;
- the secret scan, dependency advisories and hunting over every touched file and its callers
  always run fresh.

Production still needs independent acceptance from a different model, and that verifier
also confirms the delta was eligible; a disagreement means a full audit.

A delta record is never a base. Deltas cannot chain, and every unit returns to a full audit
at least every 90 days. A record written before the `audit_mode` line existed qualifies only
when its `.md` names an audit of the entire first-party source (all twelve areas, or a six-phase
`security-audit` run); delta and reuse records never do.

## Rejected alternative

**Delta records as bases (rolling window).** Each release would reset the clock, so a
codebase could go without a full audit indefinitely while assumptions drift outside the
touched files. That is cheaper per release, but it removes the periodic full read that
catches cross-file regressions.

## Consequences

- Faster gates on small releases. Speed is bounded by the size of the diff and its callers,
  not by the size of the repository.
- The eligibility checks are judgment calls (for example, whether a change is "broad"). When
  in doubt, they fall back to a full audit.
- The JSON record schema is unchanged. The audit mode lives in the `.md` record, so the
  release scripts that validate JSON keys keep working.
