# Playbook: scoped refactor

1. **Freeze scope and baseline.** Require a named module or file boundary. Never let a vague
   "clean up" grow into an edit across the repository. Record the current tests, types and
   behavior as the baseline.
2. **Diagnose and plan.**
   - `untangle-codebase`. Naming it alone gives a diagnosis and plan, and it waits for approval
     to edit; an explicit refactoring request authorizes bounded edits.
   - `blast-radius` for what the change could break outside the diff.
   - Fallback: map callers, dependency direction and duplicated rules, then propose the smallest
     behavior-preserving edits.
3. **Apply and prove.**
   - Preserve public contracts and safety checks.
   - Rerun the baseline after each coherent unit.
   - Then run the review and verify steps of the build playbook.
4. **Periodic coherence and mistake promotion.** Every ~20-30 merged PRs in high-velocity
   workflows, run a bounded coherence pass with `untangle-codebase` and `deslop` on high-churn
   modules. Promote mistake classes seen at least twice via `correct` (architecture, types,
   lint or CI check, test, then docs last, proved against a past failure) rather than churning
   rules after every ticket. Fallback if missing: review high-churn modules manually for
   duplication or sprawl and turn repeated failures into types, lint, CI checks, or tests.
