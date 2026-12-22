# Provenance

- Source: [samsantosb/ship-it — chaos-engineering](https://github.com/samsantosb/ship-it/tree/546a94594fc1de8f96ac7c89f60638d9e196a725/skills/chaos-engineering).
- Commit: `546a94594fc1de8f96ac7c89f60638d9e196a725`.
- Original procedure: [SKILL.md](https://github.com/samsantosb/ship-it/blob/546a94594fc1de8f96ac7c89f60638d9e196a725/skills/chaos-engineering/SKILL.md).
- License: [upstream MIT License](https://github.com/samsantosb/ship-it/blob/546a94594fc1de8f96ac7c89f60638d9e196a725/LICENSE), preserved verbatim in [LICENSE](LICENSE), Copyright (c) 2026 Samuel Santos.
- Adapted on: 2026-12-22. The upstream skill name is retained.

## Adaptations

Preserves the diff-scoped attack surface, 8-vector catalog, domain-criticality severity anchor,
`KILLED` / `SURVIVED` / `INCONCLUSIVE` vocabulary, 3-round and 2-try inconclusive caps,
defense-lawyer test, strict production-code read-only rule, strictly local synthetic execution,
and curated regression-test arsenal routing.

Removes all `ship-it` coupling (`${CLAUDE_PLUGIN_ROOT}/shared/*`, `docs/agents/*.md`,
`card-format` Mode A/B/C, `INDEX.md`, `pr-flow`, `autonomy` park markers, `do-task`,
`watch-pr`, and `make-guidelines`). Uses portable Agent Skills frontmatter only (removing
`version` and `disable-model-invocation`). Enforces host authorization boundaries (no implicit
commits, pushes, PR comments, or `.gitignore` edits without explicit request or authorization).
Aligns landed-code finding routing with repository test-weakening and PR-evidence policies so
skipped repros require explicit authorization and linked follow-up tracking rather than silent
skipping. Extracts the detailed vector catalog, severity table, arsenal matrix, and report
template into [references/vectors-and-report.md](references/vectors-and-report.md). No model pins,
executables, dependencies, or mandatory sibling skills are introduced.
