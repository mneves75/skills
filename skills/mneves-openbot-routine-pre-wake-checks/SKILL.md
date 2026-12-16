---
name: mneves-openbot-routine-pre-wake-checks
description: Add fail-open compiled Go pre-wake checkScripts and Executor code-mode batching to scheduled OpenBot routines so idle cycles skip at zero tokens.
license: Apache-2.0
---

# OpenBot Routine Pre-Wake Checks & Code Mode

Reduce idle token spend in recurring OpenBot routines by pairing deterministic, read-only compiled Go `checkScript` binaries with Executor code-mode batching while keeping every routine fail-open and side-effect free.

## Procedure

### 1. Audit routines and choose the gating strategy

- Call `openbot.list_routines` to inspect active, paused, and one-shot routines.
- Leave paused routines untouched; modifying inactive schedules risks unintended side effects.
- Do not attach a skip `checkScript` to one-shot audits or routines that must always wake (such as mandatory stats collection, manual review, or live cross-agent status checks), because local scripts cannot safely prove every external condition.
- For routines that depend on external APIs without local read-only credentials, keep them waking (or use a single-call read-only collector) and surface the missing credential as a user decision instead of inventing workarounds.
- For fleet-wide rollouts, call `openbot.list_agents` and delegate each owning agent's routines to that agent (`expectsReply: true`), because OpenBot restricts `checkScript` edits to each agent's own routines.
- If a teammate turn stops due to a restart, inspect its workspace and send a targeted resume brief so it verifies what was already built and finishes binding.

### 2. Build a read-only compiled Go `checkScript`

- Compile a Go binary to `<workspace>/scripts/<check-name>` and keep source and tests in `<workspace>/src/<name>/` (or `<workspace>/scripts/<name>/`).
- Prefer compiled Go over shell scripts because the OpenBot scheduler runs with a stripped environment (without `$HOME` or shell profile variables), which breaks typical shell scripts.
- Keep the binary strictly read-only: use read-only database access (for example `/usr/bin/sqlite3 -readonly -json` or read-only SQLite URI flags) and isolated state flags so checks never mutate operational files, publish, or trigger side effects.
- Enforce a bounded timeout (for example 40–45s) on network or multi-source checks so slow upstreams never stall the scheduler.
- Print `{"wakeAgent": false}` on the last stdout line (exit `0`) only when every check proves zero pending work.
- Fail open on any error, missing file, invalid JSON, or ambiguous/pending state by printing `{"wakeAgent": true}` or exiting non-zero, because skipping a required run is worse than spending one wake turn.

### 3. Batch multi-step tool calls with Executor Code Mode

- For routines that make multi-step MCP or Executor calls, update the routine instruction to batch those calls inside a single `executor.execute` JavaScript program that returns only the compact fields needed, keeping raw payloads out of model context.
- Preserve all original schedules, policies, content rules, and approval gates intact when updating instructions.

### 4. Test under a clean environment and bind the routine

- Run `go test -count=1 ./...` and `go vet ./...` (plus `go test -race -count=1 ./...` when concurrent). Cover idle skip, pending-work wake, and fail-open error cases.
- Run the compiled binary under `env -i PATH=/usr/bin:/bin ./scripts/<check-name>` against clean, wake, and error fixtures to mirror the scheduler's stripped environment.
- Verify that operational databases and state files remain unchanged (same mtime, size, and hash) after dry runs.
- Bind the binary with `openbot.update_routine` (`checkScript: "<check-name>"`) and verify with `openbot.list_routines` that the binding is saved, the routine stays active, and original rules remain intact.

## Expected Result

- Present a concise summary table of updated routines (routine name, schedule, `checkScript`, and skip condition), noting any intentionally ungated or paused routines.
- Clearly distinguish directly verified checks from teammate-reported results.
- State what remains unverified (such as real token savings before the next scheduled cycles execute).
- Highlight any blocker requiring a user decision (such as authorizing a read-only API key) and report any out-of-scope live alerts observed during dry runs without taking external action.

## Verification Checklist

- `go test -count=1 ./...` and `go vet ./...` pass.
- `env -i PATH=/usr/bin:/bin ./scripts/<check-name>` prints `{"wakeAgent": false}` (exit `0`) on clean fixtures and wakes (`{"wakeAgent": true}` or non-zero exit) on pending work or errors.
- Operational files and databases are untouched by dry runs.
- `openbot.list_routines` confirms `checkScript` bindings and preserved instructions.
