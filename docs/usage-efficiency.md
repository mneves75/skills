# Using skills with less repeated work

Keep one coherent outcome per session. Start with the smallest relevant skill, and read only
the references that its current branch needs. Skill descriptions are discovery pointers;
entrypoints should carry shared constraints and conditional routes rather than entire catalogs.

Use the [situation-routing policy](skill-routing.md) to choose by goal and current phase.
Keep small follow-ups on the same route; reassess at review and release boundaries. Selection
quality and instruction compliance need separate evidence, even when metadata becomes smaller.

Use a compact task contract:

```text
Task: <specific problem or module>.
Acceptance: <observable success, failure behavior, required checks and evidence>.
Constraints: <scope, ownership, behavior to preserve, existing authority>.
Delivery: Complete and check each requested outcome within the stated authority. Report what
the reader can use, what you verified, and any assumption or blocker that affects the result.
Target: <discussion, local patch, PR, or authorized external destination>.
```

Infer fields already established in the session. Link accessible large logs or source identities
instead of pasting transcripts. A discussion-first handoff preserves its assessment boundary;
an approved implementation continues without repeated permission for the same action.

Send changed requirements and new observations as follow-up messages. Editing earlier
instructions or tool history can discard reasoning items and reduce cache reuse in the
Responses API. Tool calls in an API integration with this model family use Responses.
Codex CLI skills pass prompts through the CLI and use the effort selected by the host.
See [OpenAI's migration guide](https://developers.openai.com/api/docs/guides/latest-model#migration-quickstart).

| Skill | Avoidable repeated work removed or bounded |
|---|---|
| autoreview | Git filter/line-ending details load on the relevant collection branch; reuse the current frozen review instead of launching copies |
| council | Use one bounded exact-round session, invoke each available supported member once per round, retain only the relevant own-history and failure evidence, and never imply agreement is verification |
| security-audit | Choose quick/standard/deep and a strict agent budget up front; reserve critics and validation before hunting, persist coverage state, and revalidate changed source instead of repeating unchanged work |
| mneves-chatgpt-search | Preserve working discovery infrastructure; route audit, local fixes and measurement separately, refreshing only relevant official guidance |
| mneves-agent-readiness | Choose one requested assessment/output mode; static/manual triage does not masquerade as a runtime maturity score |
| mneves-expert-review | Combine challenge perspectives in one pass; compare distinct options without open-ended generation |
| mneves-fable-orchestrator | Use ordinary or bounded workers by scope, reserve specialists for justified difficulty, and resume multi-round lanes |
| mneves-handoff | Carry compact checked context, acceptance, authority and blockers; disclose the discussion template conditionally |
| mneves-security | Separate audit/fix/delivery authority; keep current standards in a source reference and retain evidence without claiming untested provider controls |
| mneves-teach-back-srs | Load only teach-back, review, stats or export; resolve the helper once from its installed location |
| mneves-verify | Choose behavior probes from the frozen criteria; preserve independence and high-risk model requirements |

Model, effort and speed defaults belong in the active host configuration or a skill's explicit
defaults owner. Preserve caller overrides. Use a capable ordinary route for routine work,
a cheaper route for bounded tasks, and stronger specialists when requirements or observed
difficulty justify them. Judge seat cost by total tokens, turns, and wall time per accepted
task rather than per-token list price alone: avoid maximum-effort verbosity on budget seats
and minimal-effort quality drops on heavy-executor, planning, or review work. A prose model request
does not configure a dispatched process.

Required repository gates, complete requested scope, secret scanning, isolation, consent and
privacy stay binding. Lower usage is not permission to omit proof or declare a blocked check
passed. Retry an unchanged blocker only after a relevant capability/input change or a bounded
transient retry. A smaller tool-history budget requires saving full critical output as a local
artifact, not discarding it.

## Use one coordinator across hosts

Choose the parent once. The parent owns the requested outcome, authority and final proof.
If the model already divides planning and execution internally, let it finish a single
coherent change. Add a child only for a separate deliverable, a capability the parent
lacks or an independent check. An automatic model switch inside a session cannot prove
independent review.

| Entry point | Where the work goes | Avoid |
| --- | --- | --- |
| T3 Code or a compatible fork | Use the [T3 dispatch reference](../skills/mneves-fable-orchestrator/references/t3-dispatch.md) for explicit children. Resolve the destination's provider and model from the current thread. | Starting a second native worker for the same result or polling a task with a completion notification |
| Codex | Keep the coordinator on decisions. Give one scoped change to an explicit worker and send a failing check back to its owner. | Forking the entire history for a small search or assuming the parent's model is the child's model |
| Claude Code | Use the bounded role for extraction, the ordinary role for edits and the reviewer for a fixed target. | Using the most expensive role to reformat test output |
| Antigravity | Let the chosen orchestrator manage a single trajectory or assign a concrete fast worker a bounded implementation. Revisit the plan when evidence invalidates it. | Running an extra planning panel around every automatic handoff |
| Linked machine | Prefer offloading a deterministic build or test when that is the only missing capability. Verify permission, revision and toolchain first. | Sending a conversation, credentials or a second implementation to reproduce a build |

Keep configuration specific to its owner. Shared instructions define responsibility and
stop conditions. The host maps roles to its available models. The destination verifies
its effective selection. Treat a different host, account and model as separate facts.

### Check local T3 coverage

For an authorized project, run from this repository using Python 3.11+ with SQLite JSON
support. Supply the local T3 v2 database and exact workspace root on each machine.

```sh
python3 tools/scripts/t3-usage.py /path/to/statev2.sqlite --project /path/to/checkout
python3 tools/scripts/t3-usage.py /path/to/statev2.sqlite --project /path/to/checkout --day 2026-12-10
```

The default project is the current directory. An explicit root must match the stored
string exactly, including symlinks and any trailing slash. The optional date selects turns starting on
that UTC day. The reader opens SQLite read-only and extracts selected usage fields. It
prints no messages, identifiers or paths. Other schemas may require a different reader.

Only complete `main_agent` counters contribute to totals. Missing optional fields yield
`null` for the affected metric. Missing, malformed or unfamiliar records reduce coverage.
An empty result can mean the workspace path did not match. Check it before interpreting
usage. `turns_with_subagents` counts flagged main-agent turns across known statuses,
including incomplete ones. It does not count children. Never treat these totals as a
whole-task bill, add cache or reasoning subsets again, or combine mirrored host records.

## Pilot one task receipt

Start with one ordinary task and reuse its existing final report. This is an optional
measurement experiment, not an extra gate or a replacement for required verification.
Keep the receipt short:

```text
Outcome/source: <completed, blocked or abandoned; task/project and checked revision/artifact>.
Applicable gates: <check and PASS, FAIL, SKIP or BLOCKED; evidence and any skip/block reason>.
Blockers/corrections: <unresolved blockers and material corrective work, or none>.
Recording effort: <time/effort to prepare this receipt; measured, estimated or unknown>.
```

A deliberately inapplicable platform check may be SKIP. An applicable mandatory check that
cannot run remains BLOCKED or FAIL according to its existing contract; it cannot justify a
completion claim. Keep any workflow-required verifier verdict format unchanged; put this
optional receipt in the existing final report or adjacent evidence, rather than adding lines
to a strict verdict.

Add timing or usage only when the harness already provides it with reliable task attribution.
Keep input, cached input and output distinct when available, respecting the provider's counter
definitions; do not add overlapping totals. Otherwise mark the metric unknown. Session elapsed
time is not active work time, human attention, or production change lead time. Entry-point byte
reductions are context-size measurements, not demonstrated credit savings. Include corrections
and recording effort when comparing routes; do not replace missing costs with zero.

Continue only if the pilot informs a concrete decision at negligible recording cost. If useful,
observe consecutive tasks within one project, task category and harness, retaining blocked and
abandoned cases. Change one policy element at a time. Small before/after samples are case
evidence, not causal estimates or proof of unchanged defect risk. Stop collecting fields that
do not inform a decision; avoid recurring synthetic audits merely to measure an optimization.

This keeps outcome measurement contextual, as recommended by
[DORA's measurement guidance](https://dora.dev/guides/dora-metrics/). Conditional reference
loading follows the [Agent Skills specification](https://agentskills.io/specification).
