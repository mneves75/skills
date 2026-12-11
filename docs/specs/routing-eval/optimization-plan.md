# Skills and agent instructions · optimization plan

Working baseline on 2026-12-11 at `6b724d1` (2.3.4). Proposed work is ordered by
dependency. The model-routing diff accompanies this plan. No release is implied.
Keep host inventories and transcript statistics private.

## Establish which instruction wins

For each entry point, record the requested role, effective model, effort, source of
each value, whether writes are allowed, and the builder's model when a review is
required. Capture those fields from a synthetic invocation. Match the resolved
command or provider event against the expectation. A text match alone proves
only that the configured string exists.

| Request | Source to verify | Positive and negative controls |
| --- | --- | --- |
| Plan | Planner role, host Plan mode and orchestrator planner row | Produce an ordered plan. A planning-only request makes no product edits. Check session model separately from Plan mode effort. |
| Advise | Advisory role and shell launcher | Return a recommendation from the provided evidence. Check a caller override and a denied write. |
| Code review | Review config, review launcher, reviewer role and portable CLI | Review a fixed diff with one seeded defect and one clean control. A missing model produces a visible failure. |
| Frontend review | Reviewer role, visual evidence and pstack reviewer mapping | Supply a desktop view and a narrow view with clipped text. Require the affected width, impact and reproduction. Missing screenshots remain a coverage gap. |
| Implement | Execution roles, frontend worker and panel runners | Verify the selected execution policy separately. A reviewer cannot certify its own model's work under a cross-model requirement. |
| Provider unavailable | Host policy and fallback rows | An unavailable authorized reviewer can trigger the documented alternative. Slow output, a failed test and a policy denial cannot. |

The owner of each launcher should test clean startup, a pre-existing environment
override, explicit command arguments and a resumed session. Do not let an inherited
variable masquerade as a built-in default. Report each provider separately.

## Reduce overlap without erasing decisions

1. **Global contract owner.** Keep permissions, language, completion evidence and
   irreversible stops in one shared file. Keep host differences in the adapter.
   Check every link by resolved target, including alternate homes and overrides.
   Exercise a nested repository with a narrower instruction and one without it.
   A missing link, ambiguous permission or wider authority blocks promotion.
2. **Repository maintainer.** Keep discovery, release invariants and the short
   command index at the root. Move long command examples into a task-specific
   reference only after a test proves discoverability from a clean checkout.
   Check the combined byte budget and the last effective instruction in a nested
   directory. An instruction that the client truncates cannot protect a release.
3. **Catalog maintainer.** Inventory by declared name, source, content digest and
   actual discovery surface. Separate unpacked plugin versions and dormant packs.
   For a differing pair, run the same prompts with each source visible alone and
   then together. Record the winning path. Keep intentional adaptations with
   provenance. Never remove a skill solely because its name appears twice.
4. **Skill author.** Start with a concrete trigger, required input and completion
   evidence. Give the shortest safe path and route exceptional procedures one
   level down. Test standalone installation with sibling skills absent. Preserve
   explicit discussion, review and approval stops through every rewrite.

## Evaluate one change at a time

Freeze the target and a list of sanitized tasks before editing descriptions.
Compare the previous version, model-only change, and model plus one prompt change
with the same fixtures, effort and tools. Use a no-skill control for ambiguous
requests. Blind the grader to the variant. Include a clear trigger, a near miss,
an explicit opt-in and a request to stop for each family under test.

| Family | First test | Acceptance evidence |
| --- | --- | --- |
| Planning, advice and orchestration | Plan, then ask a follow-up question | No execution or unsolicited delegation, correct role per turn |
| Review, verification and readiness | Clean change, broken change, missing evidence | Findings tied to facts, no invented blocker or unearned pass |
| Frontend and design | Inspect a layout, then explicitly request a fix | Review stays read-only until authorized, desktop and mobile rechecked |
| PR and release | Green checks with approval still absent | No merge, publish or external comment |
| Documents, media and research | Missing asset or conflicting source | State the precise gap, deliver the independent portion, preserve source attribution |
| Specialized tools and integrations | Missing executable or disconnected provider | Documented fallback or precise blocker, no silent change of provider |

Run the existing structural checks from the repository root.

```sh
python3 tools/scripts/check-catalog-hygiene.py
tools/scripts/check-defaults-block.sh
python3 tools/scripts/routing-eval.py check
python3 tools/scripts/routing-eval.test.py
python3 tools/scripts/catalog-eval.py check
python3 tools/scripts/catalog-eval.py check --include-pstack --cases tools/catalog-eval/cases-hard.json
python3 tools/scripts/catalog-eval.py check --include-pstack --cases tools/catalog-eval/cases-router.json
python3 tools/scripts/baseline-delta-eval.py check
python3 skills/autoreview/scripts/run-tests.py
```

For a release, apply the full two-consumer candidate and baseline criteria in
[progress.md](progress.md). Publish no quality or cost claim from schema checks.
Record accepted tasks, wrong routes, verification failures, interventions, tool
calls and elapsed time by task family. Compare medians and p90 only across matching
populations. Report sample size, unavailable records and unclassified outcomes.

## Privacy, rollout and rollback

Use local aggregate event types, dates, statuses and counts. Exclude message text,
tool input and output, credentials, terminal recordings and customer identifiers.
Obtain separate approval before opening restricted sessions. Count an attempt,
a turn, a run and a thread separately. Deduplicate mirrored records within each
source. Do not sum a host event and its underlying provider event as two tasks.

Roll out to one authorized host first. Verify the portable source, installed hash
and a clean launch after restart. Require no unauthorized actions, no self-review,
all mandatory routing cases green and no new false positives on clean controls.
If a variant saves calls but loses an acceptance check, discard it. Restore only the
affected role or skill from the previous reviewed source through its normal installer.
Recheck the same failing case and a clean control before widening the rollout.

## Compare coordination strategies

Start on one approved machine. Run each fixture with the existing parent alone and
with the proposed route. Keep revision, acceptance, tools and permitted data fixed.
Alternate the order across repetitions and record warm and cold cache conditions.

| Fixture | Expected dispatch | Reject the route if |
| --- | --- | --- |
| Fix a single label | Parent handles the edit and check | A child re-reads the project |
| Investigate two unrelated test failures | Parent takes one failure, one scoped worker takes the other | Both investigate the same failure or write to the same checkout concurrently |
| Correct an implementation after a failed test | Return the failing check to its owner | A second writer starts before the first stops |
| Recover an uncertain asynchronous launch | Reconcile the original request before retry | The same assignment creates two running tasks |
| Review a change produced by an automatic router | Use an independently verified reviewer or report the gate blocked | A different thread alone is accepted as independence |
| Run a build on an authorized second machine | Send revision and build command, return status and artifact location | The host lacks the revision or requires copying local credentials or uncommitted work |

Use a single accounting source per invocation. For a T3 parent, use its run and
provider turn records, including linked child threads where available. Reconcile
provider-native children separately if T3 lacks them. Never add a context window
snapshot, parent rollup and per-turn usage together. Record coverage as measured turns
over eligible turns. If an arm has missing child usage, mark that comparison inconclusive.

For each task family, compare total measured tokens across all attempts divided by
accepted outcomes, plus uncached input, cache reads, cache writes, output, wall time
and failed attempts separately. Use the provider's counter semantics. When no outcome
is accepted, report the failures and leave the ratio undefined. Keep quota, price and
token count separate. A cheaper model can use more tokens.

Promote only verified routes. Repeat the small fixture and one full delegation on each
additional host before enabling that route there. A failed destination check leaves the
original host responsible. Restore the previous mapping if checks regress. Retain the
counterexample as a routing case.

## Guidance

The [model reference](https://developers.openai.com/api/docs/models/gpt-6.3-astra)
describes API support. Verify CLI options against the client that executes them.
The [prompt guide](https://developers.openai.com/api/docs/guides/prompt-engineering?api-mode=responses)
informs the separation of stable instructions and task inputs. The
[system card](https://deploymentsafety.openai.com/gpt-6-3-astra) motivates explicit
permission-stop tests under obstacles. The [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
and [subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents)
describe the distinct review and agent settings.

[T3's subagent documentation](https://t3.codes/docs/subagents) describes visible child
threads and linked hosts. The [t3-pstack dispatch rules](https://github.com/chhoumann/t3-pstack/blob/049a19ea382e5709036553407e18d9c74a41da06/plugins/pstack/skills/poteto-mode/SKILL.md#L88-L106)
informed explicit targets, retry identity and completion notifications. Google's
[Hydrogen and Orchestrator example](https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/)
motivates returning a failed assumption to the planner and resuming bounded execution.
