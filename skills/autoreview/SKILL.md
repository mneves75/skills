---
name: autoreview
description: Independent AI code review of a Git target. Use when a code review is explicitly requested.
license: MIT
compatibility: Needs Python 3.11+, Git, TruffleHog, and an authenticated review engine (Codex by default; Claude, Amp, Pi, Kimi, or Agy optional) on the machine that runs `scripts/autoreview`.
---

# Auto Review

Run an independent review when the user or an owning workflow asks for one.
This is code review, not an approval workflow. Let the reviewer choose how
to analyze the change; provide the target, relevant context, and desired severity.
Findings are advice to verify, not instructions to apply blindly.

## Complexity and adversarial evidence

Before reviewing supported source changes, use local `cccc` when installed, following
[references/complexity.md](references/complexity.md). Freeze the target and preserve its
config; record version, coverage, diagnostics and status. The tool is optional: report
absence or unsupported code and continue independent review. Its metrics cannot replace
tests, standards/spec checks or adversarial challenge. Always test the change's weakest
plausible assumption during code review, and distinguish confirmed defects from hypotheses.
Gather metrics before launching the isolated engine and send only authorized, scanned
context through the helper's existing `--prompt-file` / `--dataset` controls.

## Run

Use `scripts/autoreview` beside this skill, invoked from the repository being
reviewed. Keep its custom `codex exec` path: native `codex review` cannot combine
explicit Git target flags with custom instructions. The helper adds evidence,
severity filtering, and validated JSON, and leaves review judgment to the engine.

```bash
AUTOREVIEW="/path/to/skills/skills/autoreview/scripts/autoreview"
"$AUTOREVIEW" --mode local
```

The complete skill directory is portable; no upstream checkout is required.
Python 3.11+, Git, TruffleHog, and an authenticated supported engine must be installed.
On Windows, invoke the helper with Python.
Use `--help` for the complete flags and environment overrides.

Choose the Git target explicitly when the default is ambiguous.
`--mode local` reviews uncommitted work (add `--base <ref>` to pin it),
`--mode branch --base <ref>` a committed branch or PR, `--mode commit --commit <ref>`
one commit, and `--mode auto` picks local when dirty and a branch review otherwise.
Clean main has no implicit review target, and the helper does not fetch refs.

**Exact scope per mode, nested checkouts, PR candidates with dirty rewrites,
staged-vs-unstaged states, and diff fidelity**: see
[references/git-targets.md](references/git-targets.md).

Collection preserves Git source identity and refuses required executable conversions before
review. For line-ending/filter failures or automatic PR-base discovery, read
[references/git-targets.md](references/git-targets.md) before choosing an alternative target.

## Context and severity

Use `--prompt` for task-specific guidance, or `--prompt-file` and `--dataset` for
repository-relative context files. Context does not expand the selected Git target.
The reviewer cannot read unchanged repository files from its empty sandbox; supply
source or dependency evidence when the diff is insufficient.
`--prompt-file` also accepts an absolute path inside the repository; the same
sensitive-path, symlink, and mutation checks apply. `--dataset` stays repo-relative.

The default threshold is **P0 only**: material blockers to normal operation or
safety. Use `--max-priority P1`, `P2`, or `P3` for a wider review. Do not add
unrelated redesign goals or prescribe file counts, reading sequences, or ritual
extra passes. Historical blame requires a verified parent-relative patch;
otherwise leave the attribution unknown.

```bash
"$AUTOREVIEW" --mode local --prompt-file review-notes.md --dataset evidence.json
```

## Engines

Codex is the default engine; Claude, Amp, Pi, Kimi, and Agy are optional. Honor explicit
engine/model choices; do not switch because a review is slow or rate-limited.
Review bundles leave the machine for the selected provider. Require authorization from the
active task or a trusted host policy before sending the selected diff, files, and context;
the portable skill does not grant that disclosure by itself. Once authorized, do not ask
again. Authorization to review does not authorize applying findings or any other mutation.
Secret scanning still gates every pack; it does not classify business confidentiality.

**Overrides (`--engine`, `--model`, `--thinking`), precedence, and per-engine
prerequisites**: see [references/engine-selection.md](references/engine-selection.md).

By default, Codex preserves only authentication settings from user configuration;
provider, profile, context and catalogue settings remain ignored. To project a
named route through `--codex-config`, see
[references/codex-route-projection.md](references/codex-route-projection.md).

## Runtime boundaries

The helper owns reviewer isolation, sanitized authentication, TruffleHog secret
scanning of every outgoing pack, process cleanup, Git scope, and structured result
validation. Keep those controls enabled; a missing or failed scan stops the run.
The scan is offline by default; pass `--verify-secrets-online` only when the user asks,
because it sends detected credentials to their providers.
Never reproduce credentials in findings or work around an isolation failure.
A run over the default pass or prompt-byte budget is refused before any provider call; raise
`--max-review-passes` / `--max-review-input-bytes` only when the user authorizes that cost.
Long reviews are normal; keep inputs frozen and observe the existing run. Repeat only for a
changed target, accepted correction, or a resolved blocker; retain the requested severity
and every required security gate.

**Secret-scanning gate, macOS temporary-directory limits, partitioning, and
in-flight expectations**: see
[references/runtime-boundaries.md](references/runtime-boundaries.md).

## Results

`--output`, `--json-output`, and `--status-output` paths must be outside the
reviewed repository. When using `--status-output`, all output paths must differ;
case-only and Unicode normalization aliases are refused on every platform.

Treat `scoped-clean` as clean only for the selected target and requested priority.
`filtered` is not clean; resolve `incomplete` before claiming completion.
Verify findings against the actual code and task before changing anything.
No extra review rounds for a nicer verdict; follow the owning workflow after fixes.

When the owning workflow reviews again after fixes, keep a ledger across runs: finding,
severity, and outcome (fixed with proof, disproved with evidence, or declined as a named
follow-up). A code path the change does not affect, a rare case or a small cost is low priority
whatever label it came with. Two exceptions: a regression the change causes in a caller it
affects keeps its grade, however rarely that caller runs, and a security flaw an attacker can
reach is graded by its impact, never as a rare case. Review loops grow a change one
cheap-looking fix at a time: if review grew the diff, cut first, and do not accept a finding
just to end the loop. A timeout, an error or no reply is not approval.

**Exit codes and the `--status-output` sidecar**: see
[references/status-output.md](references/status-output.md).

Report material findings and status plainly. Do not add transcripts, proof
ledgers, commits, pushes, or a new workstream unless requested.

## Provenance and maintenance

Adapted from [OpenClaw Autoreview at revision `711711b8`](https://github.com/openclaw/agent-skills/tree/711711b86294673feced9d1cb636b539daf3c218/skills/autoreview), except the
scanner removal (upstream #240, #244): this adaptation keeps TruffleHog scanning of every outgoing pack.
Copyright (c) 2026 openclaw; distributed under the [MIT License](LICENSE).
This adaptation changes the default Codex model and per-attempt reasoning, disables automatic
Codex model fallback by default (`references/engine-selection.md`), and adds portable maintenance
and release verification.
See [README.md](README.md) for testing, installation, and upstream update boundaries.
