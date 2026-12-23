# Verify routing and T3 accounting

Baseline `6b724d1`, version 2.3.4. The [optimization plan](../docs/specs/routing-eval/optimization-plan.md)
defines the cross-host experiment. Keep host settings and private histories out of this release.

1. Use `skills/mneves-fable-orchestrator/SKILL.md` as the portable routing policy.
   Keep one coordinator, separately scoped workers and independent review. Apply
   collection changes through `collections/pstack/adaptations/` and regenerate.
   Run `python3 tools/scripts/routing-eval.py check` and
   `python3 tools/scripts/routing-eval.test.py`. Check that a quota outage permits an
   authorized fallback and that a denied action stops. Require both viewport checks.
2. Run `python3 tools/scripts/t3-usage.test.py`. Require literal workspace matches, no
   transcript output, no writes and no partial totals. An empty match yields null.
3. Run `python3 skills/autoreview/scripts/run-tests.py`. Verify explicit overrides and
   the new default at the actual command boundary. A missing view remains a coverage gap.
4. Follow [the release contract](../CONTRIBUTING.md#preparing-a-release). Compare both
   consumers against the previous release and the candidate. Preserve failed attempts.
   A broken control, missing release record or unresolved review stops publication.
   Roll back through the prior gated tag per the repository release procedure.
