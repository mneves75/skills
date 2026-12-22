# Plan 008: Keep reports and release records faithful to their inputs

From the root with Bun 1.5+, Python 3.11+ and Git, check these independent
v2.9.0 regressions before changing the implementations.

1. Render the hostile-name fixture with marked in `tools/readiness-check.test.ts`.
   Use stderr for progress, code spans for Markdown fields and visible control
   escapes for HTML. Preserve JSON values and paths, including trailing newlines.
   Run `cd tools && bun test readiness-check.test.ts readiness-launcher.test.ts`.
2. In `tools/scripts/deploy.test.sh`, require a literal records directory with
   brackets to work and the checkout root to fail. Align the Git and Python
   path handling in `deploy.sh`. Run `bash tools/scripts/deploy.test.sh`.

Require zero failures and stop if scoring changes or a refusal reaches the
fake merge. Keep the existing evidence selection and provenance rules.
