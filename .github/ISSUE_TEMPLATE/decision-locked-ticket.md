---
name: Decision-locked ticket
about: Lock upfront product, UX, and technical choices before unattended execution (1 issue = 1 PR)
title: ""
labels: ""
---

## Goal & Scope (1 issue = 1 PR)

<!-- Describe the single outcome this ticket delivers and the entry points or files in scope. -->

## Locked Decisions

<!-- Resolve and approve these before coding starts so unattended runs do not guess. -->

- **Copy / UX:**
- **Components / Architecture:**
- **Technical Choices:**
- **Non-Goals (explicitly out of scope):**

## Risk Tier

<!-- Check exactly one. Server-side CODEOWNERS and .github/pr-risk-policy.json override self-classification. -->

- [ ] `standard` (reversible change outside high-risk control-plane/auth/storage/migration paths)
- [ ] `high-risk-human-gate` (touches CI, hooks, governance, auth, storage/serialization, migrations, native config, lockfiles, security, or release gates)

## Frozen Acceptance Criteria & Required Proof

<!-- Freeze criteria before implementation. Note visual (desktop+mobile), motion (video/multi-frame), or upgrade-state checks if applicable. -->

- [ ] Criterion 1 — required proof:
- [ ] Criterion 2 — required proof:
- [ ] Failure / negative-control case (when tests, checks, hooks, or CI change):
