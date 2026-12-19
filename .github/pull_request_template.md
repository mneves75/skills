## Problem & Solution

<!-- Open with the problem in plain words, then the smallest solution. Do not lead with an inventory of edits. -->

## Locked Decisions

<!-- Link the decision-locked issue/spec, or write "N/A — no product decisions". -->

## Proof

<!-- Replace this comment with observed evidence from this session: exact commands and pass/fail summaries.
For UI changes, include desktop and mobile visual captures (or explain "no visual change").
For animation, transition, or motion changes, include video/recording or multi-frame proof — static screenshots alone do not prove motion.
For persistent-state changes, note whether upgrade/rehydration compatibility was exercised or remains NOT TESTED. -->

## Verification Integrity & Risk

<!-- Conditional single-line column-0 fields (do not wrap active values in comments, fences, blockquotes, indentation, or unchecked boxes):
- Risk-Gate (required when high-risk paths change; use `standard` only outside high-risk paths):
- Risk-Gate: human-review-required
- Weakening-Exceptions (required when added non-doc lines trigger weakening rules; exact lowercase ASCII finding IDs or `none`):
- Weakening-Exceptions: none
- Negative-Control (required when verification/test/CI/hook paths or weakening patterns change):
- Negative-Control: `python3 tools/scripts/check-pr-evidence.test.py` exits 1 on planted broken input
-->

## Attribution

<!-- Public model and harness names that produced this change. -->
