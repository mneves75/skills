## Problem & Solution

<!-- Open with the problem in plain words, then the smallest solution. Do not lead with an inventory of edits. -->

## Locked Decisions

<!-- Link the decision-locked issue/spec, or write "N/A — no product decisions". -->

## Proof & Verification

<!-- Keep exactly one column-0 ```pr-evidence JSON block (schema "pr-evidence-1") at the start of the PR body or preceded by a blank line.
Do not indent the fence, add extra info tokens, or place it inside HTML blocks, outer fences, or blockquotes. Place any other fenced code blocks and multiline HTML blocks at column 0 after a blank line.
Required keys: schema, proof_commands, risk_gate, weakening_exceptions.
Conditional keys (omit or set to null when not triggered; always validated when non-null):
- ui_evidence: required when UI paths change (status verified | no-visual-change); use not-applicable or null only when no UI paths change.
- motion_evidence: required when motion paths change (status verified with kind video | recording | frames | playback, or no-motion-change with kind "none"); use not-applicable with kind "none" or null only when no motion paths change.
- negative_control: required when verification/test/CI/hook paths or weakening patterns change (keys: command, failed_as_expected: true, observed_failure).
For persistent-state changes, note upgrade/rehydration status in prose below. -->

```pr-evidence
{
  "schema": "pr-evidence-1",
  "proof_commands": [
    {
      "command": "python3 tools/scripts/check-pr-evidence.test.py",
      "result": "Ran 11 tests, OK"
    }
  ],
  "ui_evidence": null,
  "motion_evidence": null,
  "risk_gate": "standard",
  "negative_control": null,
  "weakening_exceptions": []
}
```

## Attribution

<!-- Public model and harness names that produced this change. -->
