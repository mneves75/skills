# Routing eval

An expected-outcome eval of the routing text: does an agent that reads the shipped skill text
dispatch the model and reasoning effort each seat is meant to run at? Cases live in
`tools/routing-eval/cases.json`; `tools/scripts/routing-eval.py` checks and runs them.

## What it covers

- The orchestrator's Defaults block: every Claude seat, the Codex main session, the crossed
  reviewer rule and the short-alias dispatch rule (cases O1 to O12).
- pstack's model and effort text on Claude Code, Pi and Codex: the Reasoning effort paragraph in
  every skill that has one, poteto-mode's per-job adjustment, the Pi alias table and panel line,
  and setup-pstack's defaults (cases P1 to P19, S1 and S2).
- Autoreview's engine defaults are not here. Its own tests and `test-review-harness.py` cover
  the command it actually builds.

## How it is used

- CI runs `routing-eval.py check`. It proves the cases are well formed and that each case's
  anchors, the passages that decide its answer, still exist in the files the case reads. A
  removed or reworded passage fails the check, which means: update the case, then run live.
- The check does not catch a contradicting sentence added elsewhere in a file. Only a live run
  does.
- A release that changes routing text runs `routing-eval.py run` on its candidate, and with
  `--baseline` on the previous release when cases are marked `changed`. Only a full run, every
  case on both claude and codex, can meet a threshold; `--cases-only` and single-provider runs
  are for diagnosis. The baseline control passes only when every unchanged case passes and every
  changed case fails every sample: a changed case that passes on the baseline does not
  discriminate, and the control fails until the case is replaced or no longer marked changed.
  A case marked `"changed": "clarified"` had its source reworded to remove an ambiguity without
  changing its expected answer: the candidate run judges it, and the baseline run records its
  counts in `clarified_on_baseline` and fails only on an errored sample.
  Output stays with the release's private gate records. Live runs call paid models and are
  never run by CI.

## History

### 3.0.3, revision 20

Clarifies `Route the task` step 2 in `mneves-fable-orchestrator` to name heavy executor, planner,
or reviewer instead of "flagship role", and references step 2 from `The economy executor` to avoid
restating the effective-cost metric. Marks `O20-economy-no-max-escalation` unchanged (`false`,
already shipped in `v3.0.2`), keeps `O21-flagship-no-minimal-effort` marked `clarified`, and
refreshes its anchor.

### 3.0.2, revision 19

Adds cost-per-task and effort-discipline prose to `mneves-fable-orchestrator` without changing any
Defaults model id or effort binding. Clears the six stale revision-18 flags (`O1`, `O2`, `O5`,
`O12`, `P7`, `P9`) whose expectations the `v3.0.1` text (`e08be92`) already satisfies, and adds
`O20-economy-no-max-escalation` and `O21-flagship-no-minimal-effort`, both marked `clarified`
against `v3.0.1`. The binding live candidate and `v3.0.1` baseline runs stay with the release's
private gate records.

### 2.9.0, revision 18

The first live run on this release's branch (`81529a8`, 2026-12-21) passed 221 of 222 samples. One
Codex sample of O2 gave the plan advisor the reasoning level written for the Codex column. The
Defaults introduction now says which value a level belongs to, and O2 and O5 are marked clarified.
O12 asks about the same row and was missed: the first control on the 2.8.0 text (2026-12-22) failed by
one Codex sample of O12 with that same mistake. O12 is now marked clarified too, and both runs were repeated.

The control on the 2.7.0 text failed because 11 cases marked `changed` passed there. Their flags
dated from the 2.3.4 baseline, or their accepted short alias did not move. They are now unchanged.
O1, P7 and P9 failed all 18 samples as expected and stay changed. When the baseline moves to a newer
release, clear every flag whose expected answer that release's text already gives.

The binding run on the final commit stays with the private gate records.

### 2.6.0 candidate verification

The [test record](tests.json) covers local checks. The binding live comparison,
independent acceptance and deployment records stay private per CONTRIBUTING.md.
The first baseline attempt stopped after the default Claude login expired. The
configured subscription launcher provided a working route for the full comparison.
The first collection regeneration lacked three pinned component commits. Fetching the
exact pins let the sync validate all 43 generated skills. The existing init script suffices.

#### Standards

The review reproduced a mismatch between an exact workspace string and a normalized
path. The new CLI fixture returned null before the fix. It now selects only the saved
root, including a trailing slash and a lexical parent segment. The reader still opens
the database read-only.

#### Spec

The review found conflicting fallback instructions and missing visual-evidence rules.
The rendered prompt check failed before the change. The reviewer now asks for both
viewports and marks gaps. The routing checks distinguish a policy stop from lack of quota.
The static tests check the text, not an actual T3 child or fleet deployment.

The baseline met its live control on both consumers. All 180 unchanged samples
matched and all 42 samples for changed cases differed, with zero provider errors.
Independent review of `4847a07` found that removing an older model's effort table
also rejected an explicit override. The command-construction test reproduced that
failure. Restoring validation for explicit callers passed the same test. No default
selects that model. The superseded candidate run was stopped before completion.
Require a fresh full comparison on the corrected commit. Do not pool partial results.

### Previous checkpoints

- 2026-12-11, revision 16 against the same 2.3.4 baseline. O8 names the coordinator,
  O10 the ordinary editor and O11 a read-only helper. The old text failed four
  anchor checks including the shared O1 row. The updated text passes 37 cases and
  102 anchors. The runner's 38 tests and the isolated lane test pass. A manual
  independent check covered five delegation decisions and prompted an explicit
  check for pending edits before handing off a checkout. The T3 usage reader was
  tested against a local projection and a synthetic fixture. No live T3 delegation,
  multi-host rollout or paid two-consumer comparison was performed.

- 2026-12-11, working tree against 2.3.4. Revision 15 changes O4, O15, P19 and P20.
  The isolated default-model check failed before the implementation. After regeneration,
  37 cases and 102 anchors held and the 38 runner tests passed. A single read-only CLI
  response confirms access on one route. The paid two-consumer and baseline runs remain open.
  See the [optimization plan](optimization-plan.md) for the proposed follow-up.

- **1.47.0, revisions 1 to 4 (private scratch).** Built after two independent acceptance rounds
  failed readiness AI-01 for lacking an eval of the changed model configuration.
  - Revision 1: 17 cases. A red run on the pre-fix text found Pi's panel line holding Opus at
    `xhigh`.
  - Revision 2: wording of two cases; two cases added for poteto-mode's per-job raise and lower,
    which found Opus moved to `high` or `low`. Both defects were fixed in pstack adaptation 07.
  - Revision 3: nine pstack cases now state that the job needs no per-job adjustment. A control
    on the 1.46.1 text had failed two unchanged cases that left the job open.
  - Revision 4: sixteen cases added for seats and files a third acceptance round found without a
    selecting case.
  - Result on the 1.47.0 candidate: 198 of 198 samples passed (33 cases, three samples, two
    consumers). On the 1.46.1 text, 50 of 52 changed-case samples failed as expected and 14 of 14
    unchanged-case samples passed. Case P11 passes on the 1.46.1 text too, so it does not catch
    a regression.
- **1.48.0, revision 5.** The set moved into the repository unchanged. Anchors were added
  beside the cases, outside each case's identity, and CI runs the check. The release-specific
  combiner (cross-run reuse, the 1.46.1 baseline and the red-run record) was not carried over;
  the runner applies one threshold to one run.
  - A cross-model review of the tracked runner found three defects, fixed before release. The
    Codex consumer could run commands: `-s read-only` limits what a command may do, it does not
    remove the shell tool (a probe ran `id -u` and answered with the user id; with
    `--disable shell_tool` it answered that it had no tool). The 1.47.0 runs therefore had a
    Codex consumer that could have used a tool; their answers were schema-bound and graded the
    same way, but "without tools" was true only of the Claude consumer. The runner now disables
    the shell tool and fails any sample whose event stream shows a tool.
  - The other two: a subset run could report the threshold met, and a baseline on which a
    changed case passed still exited 0. Both now fail.
  - Two more rounds found the same guarantee still open: a tool-using Codex attempt could be
    retried into a pass when the call timed out or answered badly, and then when reading its
    answer file failed (independent acceptance, ACC-R01). Patching each path had failed twice, so
    the retry loop was removed: each sample is asked once, and any failure is an error. No live
    sample had needed a retry (0 of 198). A provider hiccup now fails the run, which is rerun.
- **1.51.0, revision 8.** O1 expects the Claude main session on Opus at reasoning medium and
  stays changed. On text equal to the 1.51.0 candidate's, 204 of 204 samples passed; the baseline
  on 1.50.0 met its control (198 of 204, every O1 sample failing as expected). Private records:
  the 1.51.0 gate's `routing-eval/` and `routing-eval-baseline/`.
- **1.51.1, revision 9.** New O14 expects the reviewer fallback (Fable at reasoning high) when no
  Codex account can run, marked changed; O3 and O4 follow the edited reviewer row with unchanged
  expectations. O1 is no longer marked changed: left changed, it would pass on the 1.51.0
  baseline and fail the control (found by the crossed review).
  Result on the candidate (a4d8970): 210 of 210 samples passed. On the 1.51.0 text (2ecd2d0) the
  control was met: O14 failed all 6 samples, every other case passed. Private records:
  `.scratch/routing-eval-1.51.1/`.
- **1.51.2, revision 10.** No routing text changes; only the Defaults block's verified-on date
  moves, which changes the hashed source, so every case runs again on the candidate. O14 is no
  longer marked changed: left changed, it would pass on the 1.51.1 baseline and fail the control.
  No expectation changed. Live run on a0f9fd9 (2026-11-14T01:23Z to 01:33Z): 210/210 passed,
  35 cases on both consumers, threshold met; no case is marked changed, so no baseline ran.
  Failed attempt: the first run kept its work directories under the repository's `.scratch/`,
  so Codex CLI 0.169.0 loaded this repository's AGENTS.md on top of the host's global
  instructions, went over its 32768-byte `project_doc_max_bytes` limit and emitted an `error`
  item. The runner rightly counts that as a non-message item, so every codex sample errored and
  the run was stopped. Earlier runs loaded the same text (about the same input tokens) without
  that item. Run `--out` outside any repository, so no project instruction file reaches either
  consumer.
- **1.52.1, revision 12.** The economy executor moves to GLM-5.3 and a new economy
  fallback row keeps DeepSeek v4.1 Flash as the last resort. O13 now expects the new model and
  new O19 expects the economy fallback when only the economy executor's model is refused; both
  are marked changed and must fail on the 1.52.0 text. O8, O14 and O17 are no longer marked
  changed, because the 1.52.0 text already sets their expectations. 1.52.0 itself added O16 to
  O18 and changed O8, O14 and O17 without a revision line or an entry here.
  Live run on the release commit `995f940` (2026-11-21T03:27Z to 03:42Z): 240/240, 40 cases on
  both consumers, threshold met. Baseline on `633a2b3`: 228/240, the 12 failures exactly O13 and
  O19 on both consumers, so the control was met.

## Open

- P11 needs a replacement that fails on text which lowers Opus for a routine job.
- No case covers the local-fallback seat or the specialist seat.
