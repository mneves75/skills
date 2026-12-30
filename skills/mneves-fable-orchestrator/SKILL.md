---
name: mneves-fable-orchestrator
description: Coordinate models and workers for delegation, parallel work, T3 Code or Codex dispatch, and long-running implementation.
license: Apache-2.0
compatibility: Codex dispatch needs the Codex CLI (`codex`) logged in, bash, and python3 on PATH; put `tools/codex-lane` on PATH (symlink or alias) for lane commands. Without Codex the routing rules still apply to your harness's own subagents.
---

# Fable Orchestrator

The main session is the sole coordinator. It owns decisions, integration, verification and
the final answer. It can finish a small task directly. A delegated worker is always a leaf.

## Roles

Roles are capabilities, not product names. Bind them to concrete models in the Defaults block
below, or in your own agent configuration — a model release should change one block, not the
whole skill.

| Role | Responsibility |
|---|---|
| Main session | Planning, advice and review: framing, design decisions, the spec, decomposition, acceptance |
| Frontend subagent | Bounded UI work: components, styling, layout, visual polish |
| Ordinary worker | Scoped implementation and routine inherited agents |
| Bounded worker | Read-only search, extraction and test summaries. Send edits to the ordinary worker |
| Heavy executor | Difficult debugging, architecture, or refactors needing stronger execution |
| Coding fallback | Fallback coding executor when the Codex execution seat cannot run (never for client, personal, regulated, or unapproved-provider repos) |
| Planner | Develop the plan before implementation; does not execute the changes |
| Plan advisor | Read-only review of a plan before a decision with real downside; nothing else |
| Reviewer | Independent code and frontend review of a fixed Git target (`autoreview` when installed) |
| Specialist | Deliberate comparison or capability-specific work |
| Economy executor | Bounded, test-first tickets on a low-cost model |

The user's current instruction beats this routing. Preserve explicit caller overrides and
specialist selections. The heavy executor is an executor: do not insert an advisor-only handoff
before it can perform ordinary implementation.
Keep simple plans in the main session. Use the planner for difficult plans that need dedicated
analysis.

Before dispatch, read the host's model routing policy file when present. Its Phase routing table governs orchestrated implementation, coordination, independent review, fixes and delivery. For these phases it supersedes the portable defaults, column rules and fallback order below. Preserve independence, sandboxing and provider restrictions.

### Defaults

The only place this skill names models. Edit this block on a model release; nothing else.
In a row with two values, the one after `|` is for Codex. A reasoning level applies only to the
value it is written with. The first value in the planner and plan advisor rows has none, so set
no effort for it.

```
main session      = Opus, latest release (Claude alias `claude-opus-5-6`), reasoning high | gpt-6.3-astra, reasoning medium (Codex orchestrator)
frontend subagent = Opus, latest release (Claude subagent alias `opus`), reasoning high | gpt-6.2-sol, reasoning high (Codex worker)
ordinary worker   = Sonnet, latest release (Claude subagent alias `sonnet`), reasoning medium | gpt-6.2-sol, reasoning medium (Codex worker)
bounded worker    = Haiku, latest release (Claude subagent alias `haiku`), reasoning medium | gpt-6.2-sol, reasoning medium (bounded Codex task)
heavy executor    = Opus, latest release (Claude subagent alias `opus`), reasoning high | gpt-6.2-sol, reasoning high (Codex worker)
coding fallback   = gemini-4-neon-xhigh, reasoning xhigh (after gpt-6.2-sol, via `agy-yolo --model gemini-4-neon-xhigh` inside an enclosing container)
reviewer          = Opus, latest release (Claude subagent alias `opus`), reasoning high | gpt-6.3-astra, reasoning high (autoreview `--model gpt-6.3-astra --thinking high`); when no Codex account can run: gemini-4-neon-xhigh, reasoning xhigh (autoreview `--engine agy --model gemini-4-neon-xhigh`), then Fable, latest release (Claude subagent alias `claude-fable-5-2`), reasoning high
planner           = Fable, latest release (Claude subagent alias `claude-fable-5-2`) | gpt-6.3-astra, reasoning high (planning)
plan advisor      = Fable, latest release (Claude `advisorModel` alias `claude-fable-5-2`) | gpt-6.3-astra, reasoning high (advice and plan review)
specialist        = gpt-6.2-sol, reasoning high (specialist execution; a specialist review takes the reviewer seat)
economy executor  = opencode-go/deepseek-v4.1-flash, reasoning high (pi or OpenCode Go CLI on approved repos; DeepSeek V4.1 Flash 1214; regular seat for bounded light and coding tickets)
```

A policy denial stops the affected action. Never change providers to retry it. A slow run
or failed test does not qualify for fallback. Check permission before each dispatch.

When a Codex coding seat cannot run (not installed, out of quota or not signed in), the coding fallback runs in its
place through the fallback CLI inside a sandboxed dedicated worktree (see
[references/codex-dispatch.md](references/codex-dispatch.md)) — never in a repository that declares
client, personal or regulated data, or one whose owner has not approved that provider; host-policy
or task restrictions on a provider are not a reason to route around them, and disclosure must be
authorized before dispatching. Unattended execution requires both explicit owner or host
authorization and an enclosing external container or VM sandbox that bounds files, credentials,
hooks, plugins, and workspace MCP servers, and never widens permissions beyond the authorized
Codex seat; without an enclosing container or VM, report the coding fallback blocked. Record the
substitution and the error each Codex account returned.

When review runs, a seat never reviews what it built. That covers the workers, the heavy executor,
the coding fallback, the economy executor, and the main session when it kept the hardest part: a
change is reviewed by the reviewer value in the other column from the seat that built it, and a
coding fallback or economy executor change by either column's reviewer (never the same model).
When no reviewer value allowed for a change can run except the Codex one, and no Codex account
can run (not installed, out of quota or not signed in), the reviewer row's first fallback reviews in its place, in a fresh
read-only context, gates and security acceptance included — through `autoreview` when installed
(see [references/codex-dispatch.md](references/codex-dispatch.md)) — except in a repository that
declares client, personal or regulated data, or one whose owner has not approved that provider
(host-policy or task restrictions on a provider are not a reason to route around them; authorize
disclosure before dispatching). When `autoreview` or that first fallback is unavailable, or
disallowed by that data or provider policy, the reviewer row's second fallback reviews in its
place, in a fresh context, gates and security acceptance included. Record the substitution and the
error each skipped seat returned. A fallback never reviews a change its own model built; when it is
excluded and no other model can review, report the gate blocked, and the economy executor does not
take that review.
Planning and plan advice run only on their own seats. Crossing means the change leaves for the
other provider: authorize that disclosure as you would for any review provider before dispatching
it.

Verified against the vendor model lists on 2026-12-30; a release re-verifies every id above and
updates this date (CI requires it to match the release date, and that the values named above
appear nowhere else in this file). A seat that names a versioned alias stays on that release
when the host's short alias moves; check what each short alias resolves to on every release.
A dispatch tool that accepts only short aliases cannot take a versioned id: set it in the
agent definition's model field instead.

### The economy executor

The economy executor row is a proactive regular implementation seat for light tasks, bounded
refactors, CLI fixes, and test-first coding tickets (with parallel tool calling and multimodal
vision) when the repository is approved for third-party routing and the work is objectively
checkable. Dispatching to it sends the code to that row's provider, so:

- Never send it a repository that declares client, personal or regulated data, or one whose
  owner has not approved that provider. Host-policy or task restrictions on a provider are not a
  reason to route around them.
- Keep tiny in-session reads (<30s) on the host's native explorer; offload bounded coding and light
  execution out-of-process with `pi -p`, the provider CLI, or T3 `delegate_task` using the brief
  format below.
- Say which seat built the change in the first status line and in the final report. A silent
  choice hides which model produced the evidence.
- Never take it when the caller, the repository, or a gate names a model. Report that gate as
  blocked instead.
- It cannot satisfy cross-model review of its own output: it reviewing its own output is
  self-review, and two sessions of the same model are still self-review. If no other model can
  review, report the review gate blocked instead of running it.
- Nothing else relaxes. Effort selection, evidence, acceptance and permission rules are the
  same, and this seat gains no authority another seat lacked.
- Follow step 2's effective-cost rule (tokens, turns, and wall time per accepted task, not
  per-token list price alone). Keep this seat on bounded, test-first, bulk, or
  long-context tickets; do not push it to maximum reasoning effort for open-ended,
  multi-turn, or deep-reasoning work where reasoning verbosity and extra tool loops
  cost more and run slower than an ordinary worker at a restrained effort level.
  Escalate to an ordinary worker or heavy executor instead of raising this seat's
  reasoning budget.

It is also the only substitute, apart from the coding fallback and the reviewer row's named
fallbacks, when no authorized primary seat for a role can run: not installed, not signed in or out
of quota. Record why each applicable primary failed, and announce the
substitution the same way. If its model cannot run and no other authorized seat for the role can,
report the seat blocked.

Reasoning-effort names are vendor enums and change; if one is rejected, read the CLI's `--help`
rather than guessing a neighbouring value.

## Route the task

For explicit `council`, `convene the council`, or independent multi-CLI deliberation requests, use
`council` when installed; it owns bounded independent deliberation, member safety and the
transcript. Without it, say it is unavailable and use the main session's solo plan marked
un-counciled. Do not turn ordinary delegation, expert review or verification into a council
implicitly; provider disclosure and the requested round/cost bounds remain binding.

Red-team a non-trivial plan before dispatch. Check the riskiest assumption, likely failure
and cheaper alternative. State the decisive test and whether to proceed, test first or stop.
Keep product decisions, authority changes, session-only work and tasks cheaper than a handoff
with the coordinator.

1. Choose one dispatch mechanism. In T3 Code, first read
   [references/t3-dispatch.md](references/t3-dispatch.md). Else use the host's native roles
   or the lane below. Never send the same work through two mechanisms.
2. Give one substantial, separable task to the least costly authorized role that can prove it,
   judged by expected tokens, turns, and wall time per accepted task rather than per-token
   list price alone. Set model and effort at dispatch, and avoid dialing a heavy executor,
   planner, or reviewer down to a minimal effort tier when doing so degrades coding or
   deliverable quality. Caller choices and host policy override portable defaults.
   Add workers only for independent outputs or required review. Give concurrent writers
   disjoint paths and isolated worktrees. Never disturb another writer's pending changes.
   Size parallel concurrency to available RAM and disk, and run at most one heavy benchmark per
   machine at a time. The coordinator is the sole delivery owner: workers never publish branches,
   PRs, comments, or releases.
3. Set a return condition. On a failed assumption, repeated failure or scope change, the worker
   returns evidence. The coordinator narrows the diagnosis or revises the plan, then sends
   only the correction to the same capable worker. Escalate only the unresolved part. Keep
   approval stops and retry limits. Never retry an unchanged denial through another route.

Use the reviewer only when the user, repository, or risk requires independent review. A
different-model requirement needs an explicitly selected reviewer allowed by the host policy;
ordinary review defaults do not satisfy it automatically. The reviewer row's named fallbacks,
under the conditions above, are such selections. If none is available, report the gate as
blocked. The planner and plan advisor serve planning and advice only and never execute
implementations. A model shared with the reviewer must run in a fresh reviewer context
and must not have built the change.

For a Codex dispatch from another harness, one round is `codex exec`, and `tools/codex-lane`
(shipped here) keeps a thread alive across rounds. `codex-auto` appears in the reference as a
personal profile-selecting launcher; it is **not shipped with this skill** — substitute plain
`codex exec` if you do not have it. Read
[references/codex-dispatch.md](references/codex-dispatch.md) before the first `codex exec` or
lane command; it owns flag placement, continuity, failure classes, and the optional launcher.

A multi-phase goal that must continue across many rounds needs a driver that survives context
loss — a lane, a checked-in plan file, or your harness's own long-task mechanism. A long task
alone does not authorize pushes, deployments, destructive operations, or other external writes.
When nobody is watching the run, a question in an ordinary message goes unseen: ask through the
harness's question tool with the full context and a recommended option, and if it returns no
answer, take the safe path (leave the work unmerged and undeployed) and lead the final report
with the question.

## Delegation brief

Give an independent worker a fresh context. Send only relevant facts, accessible file pointers
and hard constraints verbatim. Fill in this brief once, without forwarding the thread.

```text
Goal and ownership — outcome, repository, revision, exact paths, callers and behavior to keep.
Evidence — observation, expected behavior and smallest reproducer.
Limits — shared tree, preserve others' changes. No subagents, advisor, cross-session memory,
PR watching, branch/PR/comment/release publication, or unauthorized external writes. Use bounded reads. Resolve reversible details
by small experiments. Return product questions, permission stops and failed assumptions.
Frontend review — inspect desktop and narrow-screen captures. Report missing views as
coverage gaps. For clipping, give the width, impact and reproduction.
Proof — exact checks and expected results. Add no extra gates. Report an unmet check honestly.
Return — result, changed paths, proof and unresolved risk. Cite large artifacts by location.
```

Only the owning session watches a PR. Distinguish pre-existing issues from new failures.
Keep replies short unless the task requires full evidence or a specific format.

## Accept delegated work

Inspect the actual diff and merged surface. Run the focused proof yourself or verify captured
output. A worker's "tests pass" is a claim; proof is what you observed in this session, and
green mocked tests do not prove user-visible behavior. Review guard, budget, fixture, and test-helper edits closely because they can weaken the
check rather than fix the behavior; a commit message you did not commission is a lead. Check the brief's assumptions and production rules; test
existence is not a substitute for the required behavior.

Read the diff for shape as well as behavior: fewer, deeper modules with smaller interfaces; input
checked once where it enters and trusted after; one-off logic written where it is used, not split
into a function ahead of a second caller.

Bind each claim to the right task, project/session and source revision before accepting it.
Inspect the cited artifact and reconcile the strongest counterexample; a missing record or
an unused instruction is not proof of a workflow defect. Check the format and coverage of a
collector before making absence claims. Label measured facts, estimates and unknowns; do not
infer savings from instruction size or attribute total session usage to one task without proof.
Separate proposals, measured results, and projections; never extrapolate monetary spend from
local CPU time or sum overlapping gains; and re-measure the combined final change set before
accepting aggregate improvement claims.
Retrieve bounded relevant excerpts, keeping full critical output locally when needed.

Use an independent fresh-context review when risk, the repository, or the user requires it; it
runs on the reviewer role. Never count self-review, passing tests, or CI as an independent review
verdict: if no independent reviewer can run, mark the review gate blocked and continue only
non-dependent work. When a consequential architectural assumption is disputed, consult independent
reviewers in parallel rather than chaining speculative passes. `autoreview` is a sibling skill in
this repository, not shipped with this one; without it, run the reviewer role read-only on the
diff with a self-contained brief.

For code review, always include an adversarial challenge to the weakest plausible assumption.
When `cccc` is installed, collect complexity evidence for supported changed source before
dispatch and supply the version, target/config identity, file coverage, diagnostics and status.
The separate `autoreview` skill owns its detailed complexity reference; single-skill installs
may lack it. Then run `cccc --no-cache --min 0` on focused source with the owning config,
reconcile expected files and parsing errors, report missing/unsupported/incomplete evidence,
and continue independent review. Scores never replace tests or standards/spec judgment.
Routine edits need only proportionate deterministic checks. If a correction is needed, continue
the existing agent or lane so it retains context.

Delegation never widens permission. Destructive or irreversible actions, credentials (reading, printing, rotating or using a secret),
external writes (remote services, publishing, messages outside the session), and scope expansion
keep the main session's approval boundary.
