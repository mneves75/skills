# Coordinating work in T3 Code

Use the current thread as the coordinator. A model with internal orchestration can do
a whole task itself. Add an explicit child for a distinct artifact, a different capability
or independent review. Never layer a second general coordinator over the first.

## Before dispatch

Inspect the tools attached to this thread and the destination's available models. T3 Code
and forks can expose different schemas. Use `delegate_task` when available and authorized.
Without it, keep the task local or use one permitted native worker if T3 visibility is
optional. Report a missing required capability. No plugin installation is necessary.

| Job | Owner | Return to coordinator when |
| --- | --- | --- |
| Plan, resolve ambiguity, accept results | Parent or dedicated planner for a difficult decision | A product choice or permission is missing |
| Extract evidence from a large log | Read-only helper with access to the approved artifact | The source or task identity is uncertain |
| Implement a scoped change and run its test | Ordinary worker or the host's fast coding model | A caller outside its scope must change |
| Diagnose an unexpected failure | Parent or heavy executor for the failing slice | There is a minimal reproducer or a revised assumption |
| Review a fixed result | Fresh reviewer independent of every builder | Evidence supports a verdict or a required check is unavailable |

## One assignment, one owner

- Select a concrete target from the current catalog. When supported, set
  `target.providerInstanceId`, `target.model` and only advertised options. Verify the
  actual selection in child metadata. Favorites, aliases and automatic selection do
  not prove which model ran. If independence cannot be verified, keep the gate blocked.
- A role label or a prompt cannot enforce a sandbox. Confirm required access restrictions
  and provider approval first. Use a linked machine only with permission for that host
  and data. Verify checkout, revision, tools and artifact visibility there. Machine-local
  paths and uncommitted changes may be absent. Keep restricted material on its allowed host.
- For concurrent writers, use supported worktree isolation. If the base omits required
  edits, the parent keeps the work, waits for an authorized snapshot or assigns a sole
  writer after verifying it sees the exact edits in the owning checkout. Never commit
  just to make a handoff possible.
- Where supported, use asynchronous mode, a unique `clientRequestId` per assignment and
  the same ID on transport retries. Retain the returned `taskId`. Reconcile an uncertain
  launch before resending. Use completion notifications and do other independent work.
  Check status only for a concrete dependency or suspected stall.
- Send a correction to the existing child when it owns useful state. Otherwise transfer
  a compact checkpoint with revision, changed paths, failed check and next decision.
  Confirm the previous writer stopped before replacing it. A task limit is a stop on
  new dispatches. Do not bypass it with a second launcher.

## Example

A settings page clips at a narrow width. The parent owns acceptance. One frontend worker
gets the component path, failing viewport and test command. If the shared layout is at
fault, it returns the failing selector and screenshot location. The parent checks scope,
then sends the corrected constraint. A required reviewer inspects the resulting diff
and both viewport captures in a fresh context. The parent verifies the fix once.

## Parallel runtime isolation and merge ordering

- Git worktrees isolate files only, never booted simulators/emulators, Metro or dev server
  ports, DerivedData or shared build caches, or local DB/app containers. Assign each concurrent
  lane its own simulator UDID, port, and data directory (or serialize runtime verification),
  and tear down only the PIDs and handles that lane started.
- Parallel tickets need an explicit dependency order (shared schemas and contracts before
  consumers) and a GitHub Merge Queue (or re-verification on the updated merged tree) before
  concurrent merges so two green PRs do not break the default branch semantically.

## Measurement

Compare matched tasks with and without the child. Include the parent, retries, failed
attempts and verification. Count each provider invocation once even when two hosts record
it. Separate input, cache reads and writes, output and latency using that provider's
definitions. Never add a subset to its total. Unknown usage stays unknown. Keep a route
only if it preserves acceptance and improves the chosen cost or time measure.

Sources for the design include [T3 delegation](https://t3.codes/docs/subagents),
[t3-pstack dispatch](https://github.com/chhoumann/t3-pstack/blob/049a19ea382e5709036553407e18d9c74a41da06/plugins/pstack/skills/poteto-mode/SKILL.md#L88-L106)
and [Google's orchestration example](https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/).
