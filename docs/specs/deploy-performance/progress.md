# Deploy performance (2.4.0)

Goal: deploying an app with these skills had become too slow. Find where the time goes, cut
the repeated work and keep every gate.

## Where the time goes (measured 2026-12-09)

Raw material: five local Claude Code transcripts of real `ship-staging`/`ship-prod` sessions
(projects: htmlgate, flightwaittimes, llmdeepdive, capturevault, relembra-hq). Only
metadata was read: timestamps, tool names, a coarse class for each shell command, and token
usage, with [`tools/profile-session.py`](tools/profile-session.py). The window starts at the first deploy event (a ship-deploy skill load or read, a
`release.sh`, `wrangler deploy` or `deploy.sh` command) and ends at the last tag push. "Owner
answers" is the time an `AskUserQuestion` call stayed open; approvals given in ordinary chat
messages fall into idle or model time. "Test runs" counts shell commands classified as tests.

| Session | Window | Deploy CLI | Test runs | Live probes | Owner answers | Sleep/poll | Output tokens |
|---|---|---|---|---|---|---|---|
| capturevault | 70 min | 0.1 min | 2.2 min (10) | 2.5 min | – | 0.5 min | 116k |
| llmdeepdive | 278 min | 1.4 min | 13.9 min (31) | – | 122.9 min | – | 853k |
| flightwaittimes | 362 min | 5.8 min | 19.5 min (110) | 5.4 min | 1.3 min | 1.4 min | 807k |
| relembra-hq | 643 min | 1.3 min | 11.1 min (24) | – | – | 10.8 min | 671k |
| htmlgate | 2,398 min (1,076 idle) | ≤1.7 min | 66.4 min (204) | – | 334.8 min (4 asks) | 3.7 min | 2,966k |

Facts:
- The deploy commands take 0.1 to 6 minutes per deploy, so faster deploy scripts alone save at
  most those minutes.
- The profiler sums selected intervals: as model time, each
  gap from a tool result or message to the next assistant message, up to 10 minutes (longer gaps
  count as idle), so short human waits fall into it too. It does not measure the residual wall time
  or isolate production approval waits; it records 116k to 2.97M output tokens per deploy and does
  not split model time by activity.
- Test commands run 10 to 204 times inside one deploy window. The profiler does not record the
  tree each run saw, so how many of those re-ran an unchanged tree is inferred from the session
  flow, not measured.
- Waits on owner answers reach 2 to 5.6 hours (`AskUserQuestion` time). That production approval
  was requested only after staging is read from the release order the skill prescribed, not
  from the profiler.
- Release memory shows repeated independent-acceptance failures: PASS on try 7 (1.51.5) and
  try 3 (1.51.3), and two failures each in 1.52.1 and 1.52.2. Each failure came from
  record-note accuracy, not from the code.

Limits: the window still contains fix work done between deploy steps. Subagent and
background-task time is not attributed.

## What changed in response

| Cost | Change | Where |
|---|---|---|
| Owner wait at the end | Production packet sent as soon as the candidate is frozen; conditional OK on staging proof | `mneves-ship-deploy` SKILL "Ask early", phases Phase 5 |
| Repeated full suites | Each full check once per tree; fixes run only the touched tests | `phases.md` Phase 1 |
| Full audit of unchanged code | Fail-closed Delta Deploy Gate from a full-audit base only | `mneves-security` `deploy-gate.md`, ADR 0001 |
| Acceptance retries | Mechanical self-check plus "list every defect in one pass" | `deploy-gate.md` step 3, readiness step 5 |
| Reference loading | Load only the catalogs and references in scope | security and readiness SKILL |
| Duplicate reviews | No duplicate `autoreview` inside verification on the same frozen commit | `mneves-verify` |

The inherited deploy-script refactors were reverted: script latency is not the bottleneck, and
they drew review findings without a measured gain (see the acceptance rounds below). The only
script change is the `deploy.sh` merge-race and site-listing fix after round 3, for safety, not speed.

## Inherited work reviewed

An earlier session left an uncommitted 2.4.0 candidate. Reviewed and changed here:
- Reverted the `pr-wait` threading. It hung the read-error path test
  (`test_ready_stops_when_the_checks_cannot_be_read`) for 10+ minutes to save about one second
  per poll.
- Reverted the `autoreview` per-run caching of isolation checks and the parallel
  fingerprints: about 1.3 s gained on a multi-minute review in a security-sensitive tool.
- Reverted the `council` review cap of 2 and the delta patches. A third round verifies the
  second round's fixes, and the early stop already covers the fast path.
- Reverted the `mneves-motion-film` text that handed builder measurements to the independent
  reviewer.
- The inherited script refactors (`release.sh`, `verify-live.sh`, `deploy.sh`, `codex-lane`,
  `srs_db.py`) were fixed in round one, then reverted to 831f565 after round two: their gain is
  unmeasured and each refactor of a gate path drew new findings.
- Fixed the Delta Gate so that deltas could not chain: the base must state `audit_mode: full`.
- Reverted the readiness staging-to-production carry-forward: both reviews found it could
  substitute staging evidence for production-specific rows.
- Struck the inherited micro-benchmarks, which compared different inputs (358 vs 118 SHAs)
  or an exit-1 run.

## Review rounds

**Round 1: Opus reviewer, fresh context, on ae197a7: FAIL.**
- Blocker: the motion-film suite failed 2 of 4 runs because the fake Chrome wrote every
  concurrent capture to one file. The recorder now writes one file per process, and the test
  requires all three captures to end with `-- <url>`: 0 failures in 5 runs.
- Should-fix items were fixed: production delta base, verifier-confirmed eligibility, the ADR
  wording, Ask early, the follow-up re-gate, five sessions (not six), the `improve` disclosure
  and the README motion-film line. Script nits were fixed, then the scripts were reverted in
  round 2.

**Round 2: gpt-6.2-sol (reasoning high), read-only cross-model acceptance on 2ffe9c9: security
FAIL, readiness PASS.** Log: the security gate's evidence folder for 2ffe9c9 (private
`.scratch`). Dispositions:
- C2: the verifier required a full audit because the delta changed gate admission and live
  proof in `release.sh`, `deploy.sh` and `verify-live.sh`. Those files are reverted, so they no
  longer differ from the base audit at 4fe7ae4.
- High (introduced) `deploy-gate.md` same-tree reuse: a later target now reuses a delta only when
  that delta meets the later target's rule (production base, passed acceptance).
- High (introduced) readiness carry-forward: reverted; the production record comes from its own
  run.
- Medium Ask early: replaced the list of lapse conditions with a closed rule. The conditional OK
  binds to the packet as sent, and any difference other than the awaited staging proof voids it.
  The merge gate and Phase 5 point to that rule.
- Medium once-per-tree: a pass is reused only when the committed tree and every other input
  the check reads are unchanged; uncommitted-tree results are never reused.
- Medium `release.sh` ordering and retry budgets, `deploy.sh` download budget, `codex-lane` NUL
  decoding, Low `srs_db.py` WAL: the files are reverted to 831f565.
- Medium `full-stop` reuse, `mneves-mode` single review, `HOWTO.md` carry wording: reverted.
- Low profiler claims: progress now says what the profiler measures and what is inferred.
- High (pre-existing) `deploy.sh:487`, where main can move between the merge-tree check and the
  merge: disposition in the round 3 record. Medium (pre-existing) `deploy.sh:527`, a failed site
  enumeration verifying zero files: filed for a later release, because Medium findings do not
  block Both were fixed after round 3 (below).

**Round 3: gpt-6.2-sol (reasoning high), fresh read-only session, on 48f322a: security FAIL,
readiness PASS.** C1–C4 and C7 pass; the delta is eligible (C2 PASS). Every round-2 finding is
resolved except those below. Text findings fixed after round 3: `phases.md` same-tree reuse now
points to the gate's reuse rule, HOWTO states the input-aware reuse key, `mneves-verify` reuses an
`autoreview` only with the same scope, base and settings, the early-packet comparison allows the
awaited staging proof, tables lose `role="region"` (it overrode table semantics), and the
profiler and ADR claims say what is measured. These follow-ups have not had their own acceptance
round.

Resolved after round 3 (owner: "decide what it is best"), option (b):
- **High, pre-existing, `tools/scripts/deploy.sh` merge step (C9, confirmed):** `main` can
  move between the `git merge-tree` prediction and `gh pr merge`, which pins only the PR head.
  A concurrent push would then publish and make installable a combined tree nobody gated; the
  post-merge check and Pages rollback detect it but cannot prevent it. Earlier releases shipped
  with the same window. Options: (a) branch protection "require branches to be up to date"
  (a GitHub setting, outside this repository); (b) merge locally and publish with a plain
  `git push origin <merge>:main`, fast-forward only, so it lands only while `main` is still
  the checked tip or an ancestor of the merge, whose tree is the gated one either way; (c) the owner's named waiver. Chosen: (b), the only one inside this repository and
  without a waiver. `deploy.sh` writes the merge with `git commit-tree` and pushes it
  fast-forward only; the ruleset on `main` (deletion, non_fast_forward; no PR requirement)
  admits that push. `deploy.test.sh` case 10b moves `main` right after `git merge-tree`:
  78/78 pass on the new script; the old script (`DEPLOY_SH`, 831f565) fails only 10b, having
  published the combined tree. The skip-CI manual flow in CONTRIBUTING uses the same push.

Open:
- **Medium, pre-existing, `deploy.sh` site enumeration:** fixed in the same change; a failed
  or empty `site/` listing now refuses before the tag.
- C8 note: the 16 renewed readiness waivers' approval cites release 2.3.0. The owner's standing
  decision (2026-11-18) keeps them until revoked; a 2.4.0 binding record must cite it for 2.4.0.

**Round 4: gpt-6.2-sol (reasoning high), fresh read-only session, on 5037d7f: security FAIL,
readiness PASS.** C1–C3 and C7 pass; the merge race (round-3 C9) and the site listing are ruled
resolved, as are the 2.4.0 waiver renewal, same-tree reuse, stale check reuse, tables, the early
packet comparison and the ADR attribution. Fixed after round 4 (not yet accepted): the push
re-reads the PR (still OPEN, same head) and refuses an `origin` that is not
`github.com/<repo>`; the merge message no longer carries the PR title (a CI skip directive);
the resume search no longer exits `awk` early under `pipefail`; a failed push names both
outcomes; full-audit reuse is bounded to 90 days; `mneves-verify` reuses an `autoreview` only
with the same reviewer version and supplied evidence; the no-runner tests use a directory that
holds only Bun; the profiler wording matches its implementation. Not added: tests for the empty
site listing and the PR re-read (low complexity, no regex, per the task's test rule); a null
`mergeCommit` resume is covered by the publication-then-resume case.

Round 5 (gpt-6.2-sol, fresh read-only session, on 87a9056): security FAIL, readiness PASS. The
owner-delegated waiver of `PAGES-PUBLISH-BYPASS` was ruled to cover automatic publication but not the
manual rollback path. Fixed after round 5: a manual Pages dispatch behind the `main` tip publishes only a
release tag that records both gates for its tree; `deploy.sh` refuses two push URLs, re-reads the PR base,
and confirms the merge on GitHub's `main` through the API; the round's text findings are corrected and
`deploy.test.sh` gains four cases (82). The remaining part of `PAGES-PUBLISH-BYPASS` is WAIVED for 2.4.0
until 2026-12-24 (private record). Round 6 rules on these fixes; its verdict is in the private gate record
and folds into the next release's notes.

Round 6 (gpt-6.2-sol, fresh read-only session, on fe004c6): security FAIL, readiness PASS. The
waiver is VALID for the automatic part of `PAGES-PUBLISH-BYPASS`; the manual part stays open (High,
pre-existing): a rollback tag's verdict lines are text that any account with write access can create,
and no protected release-tag namespace exists. Also open: one Medium (deploy.sh push destination
binding) and Lows, listed in the private gate record. The builder's one fix round after round 5 is
spent, so 2.4.0 is not merged and not tagged.

Owner decision (2026-12-10): asked to choose (a) a tag ruleset that lets only the owner create `v*`
tags, (b) a waiver extension or (c) holding the release, with (a) recommended, the owner replied
"decide what it is best; implement everything". The builder chose (a): repository tag ruleset 29170631
(tags `refs/tags/v*`; creation, update and deletion; bypass for the owner's user only) is active. A
throwaway tag push recorded the owner's bypass and was deleted. The 29 existing tags a rollback accepts
each match their commit's `VERSION`, the first-parent `main` line and their recorded tree.

Fixed after round 6: `deploy.sh` refuses an `origin` without exactly one push URL (each `pushurl`, else
each `url`); the rollback's tag fetch fails closed, and the Pages fixture fetches from a real origin; a
failed `site/` listing is tested (`deploy.test.sh` 84/84); the round-6 text claims are cut. Each new
guard was removed from a copy of the current script or workflow, and exactly its case failed. Open in the plan:
`DEPLOY-PUSH-REWRITE` (Medium). Round 7 rules on these changes.

Round 7 (gpt-6.2-sol, fresh read-only session, on a0381c4): security FAIL, readiness PASS. No
Critical or High is open; the `PAGES-PUBLISH-BYPASS` waiver is VALID as scoped. Open in the plan:
`DEPLOY-PUSH-REWRITE` (Medium), `DEPLOY-PR-RACE`, `LEGACY-TAG-ISSUER` and `LISTING-FIXTURE` (Low).
Fixed after round 7: the candidate's private gate record restates every launch control with its
current status, and the round's text findings are corrected. During round 7, `main` received
v2.3.2 (merge `519711c`, gated and tagged by another session); it is merged into this branch, 2.4.0 is
now dated 2026-12-10 and the Defaults ids were re-verified that day. Round 8 rules on these changes.

Round 8 (gpt-6.2-sol, fresh read-only session, on 663882e): security FAIL, readiness PASS. Open High,
pre-existing: `PAGES-TIP-DISPATCH` (the manual part of `PAGES-PUBLISH-BYPASS` at the `main` tip). The
automatic-path waiver is VALID as scoped. Also open: `DEPLOY-PUSH-REWRITE` and `DRAFT-OVERCLAIM` (Medium) and
Lows, listed in the private gate record. Round 8 was the builder's last round, so 2.4.0 is not merged and not
tagged; the next step needs the owner.

## Complexity evidence

`cccc 1.8.0 --no-cache --min 0`, no config, over the 11 added or modified source files of
831f565..HEAD: 10 Python/TypeScript files parsed with 0 parse errors; `build-site.sh` (Bash) is
unsupported.
File cognitive totals moved by at most +4 (`check_media.py` 38 -> 42, `contact.py` 6 -> 9);
`capture.py`'s worst function fell from 12 to 8. The new research profiler's `main` scores 91;
it is a one-off metadata reader under `docs/specs`, not shipped in a skill, and has no test.
Scores are a reading aid; the tests and the review above carry the evidence.

## Environment notes

- `autoreview` suite: 2 of 360 tests fail (`test_shared_scratch_is_denied_but_workspace_remains_read_only`,
  both roots) because the locally installed `codex` rejects the `projects.*` config key. The same
  two fail on the base 831f565, and this release does not change `skills/autoreview/`.

- `tools` `bun test`: the "no rust runner" case timed out at 60 s on this host. The case
  inherited the host `PATH`, so `cargo clippy` ran through a slow cargo wrapper; `--skip-build`
  keeps lint checks by design. The case now spawns with a `PATH` of Bun and the base system
  tools only, which matches its premise. The suite passes 107/107 in 18 s (it was 106/107 in
  76 s).
- Not applicable to this repository: the mobile polish passes (`/break-ui` and the rest) and
  `ui-sdk`. The site has no mobile app and no component library.
