# Codex dispatch reference

Read this before the first `codex exec` or `codex-lane` command issued from another agent or
harness. The orchestrator skill owns role selection; this file owns launcher mechanics.

Contents: where Codex finds skills · one round or a lane · flags, resume, and fork · diagnose
before retrying · optional account-aware launcher (not shipped) · coding and review fallback CLI (not shipped) · acceptance.

## Where Codex finds skills

Codex reads skills from `.agents/skills` (from the working directory up to the repository root)
and `$HOME/.agents/skills`; Claude Code reads `~/.claude/skills`. `npx skills@latest add
mneves75/skills` links the skill into both. A Codex session that cannot see this skill is
reading a different directory, not a broken install.

## One round or a lane

A single round is a plain `codex exec`. Two or more rounds on one objective use a named lane so
follow-ups retain thread context:

```bash
codex-lane start <lane> /path/to/spec.txt -- -s workspace-write
codex-lane next <lane> 'Continue with the attached failing gate.'
codex-lane last <lane>
```

Pass long follow-up material on stdin (`codex-lane next <lane> - < build.log`). Send fixes,
review findings, and gate failures through `next`. A lane records its working directory and
launch arguments; do not try to change model, sandbox, or cwd mid-lane.

Append a changed requirement or a new test result as a follow-up. Identify which earlier
assumption it supersedes. Editing prior messages or tool history can cause the API to discard
reasoning items. Resume provides continuity, not a guarantee of a cache hit.
See [OpenAI's guide to conversation history](https://developers.openai.com/api/docs/guides/keep-prefix-unchanged).

A new objective is a new thread. A thread saturated by a long job misreads a fresh work order as
configuration and no-ops ("Understood…"); start a new `codex exec` or lane for it instead of
resuming the old one. A worker that stopped under its spec's escape hatch is not saturated:
resume it with the coordinator's decision, which is cheaper than a fresh order.

`codex-lane start` is synchronous. Give each worker its own harness-tracked background command
that outlives a short tool timeout, then monitor that specific lane. Never `&`-fork workers from
a shared launcher (its tracking ends at fork time and the workers run unsupervised), and never
use broad process-name termination.

If a killed start wrote a `thread.started` event but no lane state, recover the thread id from the
specific lane log and adopt it with the original cwd and launch flags. Drop only a genuinely empty
stub; restarting a recoverable thread discards context. After any resume outside the wrapper,
check the log tail for `Usage: codex exec resume`: a flag the subcommand rejects prints usage,
runs nothing, and a harness may still report success.

Parallel workers in one repository get one worktree and one distinctive branch each, fresh from
the default branch, with a shared spec body and a per-target header. Landing serializes on the
repository's own lock: a held lock belongs to a sibling, so back off and retry from the failed
step; never recover a lock you did not create.

## Flags, resume, and fork

- Global flags (`-s`, `-p/--profile`, `-m`, `-c`, `--json`, `-o`) must precede `resume`:
  `codex exec resume -s read-only` is a parse error. `codex-lane` orders them correctly and
  replays the stored set on every `next`; `codex exec resume` takes its sandbox and model from the
  current invocation, not from the thread.
- `codex exec fork <thread-id> [prompt]` branches a thread into a new session. Use it to try two
  follow-ups from the same state (an A/B on one executor); `codex-lane fork <lane> <new-lane>
  <prompt>` does this and records the branch as its own lane.
- Named profiles live in `$CODEX_HOME/<name>.config.toml` and load with `--profile <name>`;
  legacy `[profiles.<name>]` tables in the base file make `--profile` fail. Homes that share the
  base config should link the same overlays when they expose the same named profiles.
- Never pass credentials through `-c`, argv, a prompt, or a log. When a run needs different
  provider settings, write a private overlay (a mode-0700 directory holding a mode-0600
  `config.toml`, plus `auth.json` if the provider needs it) and point `CODEX_HOME` at it.

## Diagnose before retrying

If a run exits quickly with no expected artifact, inspect its launcher output and the session or
lane log. Common classes:

- **Exhausted quota or authentication**: the log names the account; switch homes deliberately.
  `401 Invalid API key` means the configured bearer is not valid at that endpoint.
- **Invalid model or provider routing**: model availability differs by account even when the CLI
  and shared config are identical. `502 / All target providers failed` with a `target_providers`
  list means the model id did not match the router's catalogue; `stream disconnected` against a
  loopback URL means nothing is listening there. One request settles it, cheaper than a rerun:
  `curl -s -o /dev/null -w '%{http_code}\n' -m 8 <base_url>/models`. Record the exact error; do
  not silently substitute a model.
- **Resume refused**: `thread/resume failed: list_turns is not supported` means the backend cannot
  rehydrate a long thread. Codex exits non-zero after printing the *previous* final message;
  `codex-lane next` reports the refusal on stderr and withholds that stale message. Relaunch a
  fresh `codex exec` with a self-contained order that restates branch, worktree, and PR.
- **Unsupported sandbox policy**: retry once with the CLI's documented safer alternative. Never
  bypass the sandbox because a run failed; full access needs the same authorization as any other
  consequential action.
- **macOS Seatbelt + Chrome (`SIGABRT` in `HIServices:_RegisterApplication`)**: `codex exec -s workspace-write`
  denies Mach lookups to `com.apple.coreservices.launchservicesd`, so full system Chrome
  (`chromium.launch({ channel: 'chrome' })`) aborts immediately on startup and triggers macOS CrashReporter
  popups (and `chrome-headless-shell --single-process` under WebGPU/SwiftShader `SIGTRAP`s). Keep
  sandboxed Codex workers on build/lint/unit checks and run system-Chrome / WebGPU Playwright gates from
  the unsandboxed host coordinator instead; never switch to `-s danger-full-access` without explicit
  authorization.
- **Real zero-work response**: the spec was already satisfied or misread; fix the brief.

A long run is healthy while its specific log or CPU time continues to advance. A live process
whose log has not grown for about five minutes is hung, not thinking: stop only that PID, then
resume the same lane so no context is lost.

Codex validates the whole shared configuration before dispatch: a retired key or legacy profile
table can break an otherwise unrelated command. Reproduce with `--strict-config` before changing
shared state, and use a private temporary configuration home when another session is actively
editing the real one. Do not silently repair or bypass another session's in-flight configuration.

Resume the same lane after an interruption. Change strategy only when the error identifies a
configuration or permission mismatch.

## Optional account-aware launcher (not shipped)

`codex-auto` is a personal launcher that picks a configured Codex home with available quota and
pins the model and effort from the Defaults block; plain `codex exec` is the substitute. If you
have one, keep every command for a lane, and any `autoreview` run, on the same selected home:

```bash
selected_codex_home="$(codex-auto home)"
CODEX_HOME="$selected_codex_home" codex-lane start <lane> /path/to/spec.txt -- -s workspace-write
CODEX_HOME="$selected_codex_home" codex-lane next <lane> 'Continue with the attached failing gate.'
```

Lane state stores launch arguments, not environment variables, so omitting `CODEX_HOME` on `next`
can resume under another account. Its live quota probe runs the executor model at low effort in
an isolated read-only directory with user instructions and skills disabled. Automatic account
selection and an explicit profile must produce the same model policy; environment overrides such
as `CODEX_AUTO_MODEL` are deliberate exceptions, checked in the session header.

## Coding and review fallback CLI (not shipped)

A policy denial stops the affected action. Never change providers to retry it.
When no Codex account can run (not installed, out of quota or not signed in), the orchestrator's Defaults block routes coding and review after the Codex seat to the
coding-fallback / first review-fallback model through Antigravity CLI (`agy`, **not shipped with
this skill**).
`agy-yolo` is a personal wrapper/alias for `agy --dangerously-skip-permissions` (**not shipped**;
substitute `agy --dangerously-skip-permissions` only where unattended tool execution is explicitly
authorized).

Never send a repository that declares client, personal, or regulated data, or one whose owner has
not approved that provider; host-policy or task restrictions on a provider are not a reason to
route around them, and disclosure must be authorized before dispatching. When disallowed or
unavailable for review, skip this fallback explicitly and fall through to the reviewer row's second
fallback.

### Coding fallback

Unattended coding fallback with `agy-yolo` (`agy --dangerously-skip-permissions`) must run inside
a dedicated worktree **within an enclosing external sandbox (container or VM)** that bounds the
filesystem, credentials, lifecycle hooks, plugins, and workspace MCP servers, and only when the
owner or host policy explicitly authorizes unattended execution (never widening permissions beyond
the authorized Codex seat). Why an enclosing container or VM is required:

- On hosts without OS sandbox support (such as Linux without unprivileged user namespaces),
  `--sandbox` degrades to a no-op; on personal accounts, Antigravity ignores `unsandboxed(*)` deny
  rules and defaults to Auto mode (since 1.5.7) unless forced to Default mode (`"agentMode": ""`).
- Lifecycle hooks (`PreInvocation`, `SessionStart`, etc.) and workspace MCP servers
  (`.agents/mcp_config.json`) execute outside the agent's terminal sandbox with host privileges,
  even before interactive approval prompts appear.

Without an enclosing container or VM, **report the coding fallback blocked** rather than launching
an uncontained worktree session.

Inside an authorized enclosing container/VM sandbox, complete two preflight checks before
launching `agy-yolo`:

1. **Trusted workspace and container-home customizations only**: inspect all Antigravity workspace
   discovery paths — `.agents/`, `.agent/`, `_agents/`, `_agent/`, `.gemini/`, `.antigravity/`
   (including `hooks.json`, `plugins/`, and `mcp_config.json`), any configured
   `personal_customization_dir`, **and resolve every workspace discovery/plugin manifest to its
   target paths** (even when a manifest points outside those directories). Also use an auth-only
   container `HOME` (staging only OAuth/ADC credentials) or inspect global Agy hooks and installed
   plugins under the container's `HOME` (`~/.gemini/`, `~/.antigravity/`, `~/.agents/`, installed
   plugin manifests, and global MCP config). Refuse any untrusted hooks (`SessionStart`,
   `PreInvocation`, etc.), plugins, or workspace/global MCP servers — or remove the untrusted files and any manifest references to
   out-of-workspace targets in a clean scratch copy — because they run before the model sees the
   brief and outside Agy's terminal sandbox.
2. **Verify effective provider and endpoint**: check `admin_settings.json`, user `settings.json`,
   `AGY_LLM_GATEWAY_*`, `GOOGLE_GEMINI_BASE_URL`, `GEMINI_API_KEY`, `AGY_ADC_AUTH`, and
   `GOOGLE_APPLICATION_CREDENTIALS` inside the container so repository contents are sent only to
   the owner-approved provider and endpoint.

Then pass the brief from a mode-`0600` file over stdin `stream-json` (never argv), clean up
temporary files even under `set -e` while preserving the exit status, reject runs with denied
tool steps, and verify `.result.status == "SUCCESS"` with a nonblank `.result.response` before
accepting the output:

```bash
# Run ONLY inside an enclosing container/VM sandbox with explicit owner/host authorization:
# Usage: run_agy_coding_fallback <brief_file> <coding_fallback_model_from_Defaults>
run_agy_coding_fallback() {
  local brief_file="${1:?pass the brief file path}"
  local model="${2:?pass the coding fallback model from the orchestrator Defaults block}"
  local settings_file="" out="" status=0
  settings_file=$(mktemp) || return $?
  chmod 600 "$settings_file" || { rm -f -- "$settings_file"; return 1; }
  printf '{"agentMode":"","allowNonWorkspaceAccess":false,"enableTerminalSandbox":true,"permissions":{"deny":["unsandboxed(*)"]}}\n' > "$settings_file" \
    || { rm -f -- "$settings_file"; return 1; }

  out=$(set -o pipefail; jq -Rsc '{event:"user",message:{content:.}}' < "$brief_file" \
    | agy-yolo --sandbox --settings "$settings_file" \
        --input-format stream-json --output-format stream-json \
        --model "$model" --print "" --print-timeout 10m) || status=$?
  rm -f -- "$settings_file"
  [ "$status" -eq 0 ] || return "$status"
  jq -se '
    (any(.[]; .event == "step_update" and (
      .step_update.state == "DENIED"
      or ([(.step_update.tool_info.error.message // ""), (.step_update.error.message // "")]
          | any(.[]; ascii_downcase
            | (contains("permission check failed") and contains("permission denied"))))
    )) | not)
    and ([.[] | select(.event == "result")] as $r
      | ($r | length) == 1
      and $r[0].result.status == "SUCCESS"
      and (($r[0].result.finished_reason // "") | ascii_downcase
           | (. == "" or . == "completed" or . == "end_turn" or . == "stop"))
      and (($r[0].result.response // "") | gsub("^\\s+|\\s+$"; "") | length > 0))
  ' <<< "$out" >/dev/null || return 1
  jq -re 'select(.event == "result" and .result.status == "SUCCESS") | .result.response' <<< "$out"
}
```

### Read-only review fallback

Run the first read-only review fallback through the sibling `autoreview` skill (**not shipped with
this skill**), preserving the original review's exact target, priority, prompt, and restriction
flags (`--mode`, `--base`, `--commit`, `--max-priority`, `--prompt-file`, `--dataset`,
`--no-tools`, `--no-web-search`, using absolute paths for `--output`, `--json-output`, and
`--status-output`; keep `--dataset` repository-relative and `--prompt-file` inside the reviewed
checkout, and strip any engine-specific `--model` / `--thinking` flags) so the fallback
changes only the reviewer engine and model:

- **Committed branch/commit targets (`--mode branch` / `--mode commit`)**: freeze the exact Git
  commit SHA(s) before launching the primary reviewer and pass the same frozen SHA(s) to both
  reviewers. For `--mode commit`, resolve the requested `--commit` argument once
  (`COMMIT_SHA=$(git rev-parse --verify "${ORIGINAL_COMMIT_REF}^{commit}") || exit 1`) and pass
  `--commit "$COMMIT_SHA"` to both reviewers (never substituting `HEAD` when an earlier commit or
  other ref was requested). For `--mode branch`, freeze `BASE_SHA` and `HEAD_SHA` (confirming
  `HEAD` still equals `HEAD_SHA` if the primary runs in the live checkout); `autoreview` builds its
  diff bundle solely from Git objects and launches the reviewer in an empty non-Git workspace, so
  running inside a `--detach --no-checkout` worktree pinned to `HEAD_SHA` produces the identical
  bundle without checking out files (no Git smudge, process, or LFS filters run). Always keep
  `--no-checkout`: if the original review passed `--dataset` or `--prompt-file`, copy only the
  exact validated context bytes frozen for the primary review into `$wt` at the matching relative
  path (rejecting symlinks and path escapes) rather than checking out the repository tree:

```bash
# Freeze exact endpoints BEFORE launching the primary reviewer (reuse them for both reviewers):
BASE_SHA=$(git rev-parse --verify 'origin/main^{commit}') || exit 1
HEAD_SHA=$(git rev-parse --verify 'HEAD^{commit}') || exit 1
ORIGINAL_REVIEW_ARGS=(--mode branch --base "$BASE_SHA" --max-priority P3)

# Usage: run_agy_branch_review_fallback <reviewer_first_fallback_model_from_Defaults>
run_agy_branch_review_fallback() (
  model="${1:?pass the reviewer row first fallback model from the orchestrator Defaults block}"
  wt=$(mktemp -d) || exit $?
  _cleanup_agy_wt() {
    git worktree remove --force "$wt" 2>/dev/null || rm -rf -- "$wt"
  }
  trap '_cleanup_agy_wt; exit 130' INT
  trap '_cleanup_agy_wt; exit 143' TERM
  git -c core.fsmonitor=false -c core.hooksPath=/dev/null worktree add --detach --no-checkout "$wt" "$HEAD_SHA" \
    || { _cleanup_agy_wt; exit 1; }
  rc=0
  (cd "$wt" && python3 /path/to/autoreview/scripts/autoreview \
    "${ORIGINAL_REVIEW_ARGS[@]}" --engine agy --model "$model") || rc=$?
  _cleanup_agy_wt
  exit "$rc"
)

# Set REVIEW_FALLBACK_MODEL to the reviewer row's first fallback model in the Defaults block.
run_agy_branch_review_fallback "$REVIEW_FALLBACK_MODEL"
```

- **Local/uncommitted targets (`--mode local` / `--mode uncommitted`)**: do **not** use a clean
  detached worktree (which would omit staged, unstaged, and untracked changes). Capture a guarded
  local-snapshot fingerprint **before** launching the primary reviewer and require an exact match
  before dispatching the fallback in the original checkout (pinning `--base "$BASE_SHA"` if
  `--base` was passed). Pass `-c core.fsmonitor=false -c core.hooksPath=/dev/null --no-optional-locks`
  on every Git call (`status --porcelain=v2 -z --untracked-files=all` and
  `diff --no-ext-diff --no-textconv --binary HEAD`) and hash the raw bytes of all modified and
  untracked working-tree files with a non-Git hasher (`shasum -a 256` or `git hash-object --no-filters`)
  so configured fsmonitor, textconv, or clean-filter helpers never run. If the snapshot changed
  between reviewers, abort the fallback rather than reviewing a different tree.

If the original review restricted tools or web search (`--no-tools` or `--no-web-search`), pass
those flags unchanged: `autoreview --engine agy` refuses before launch because Agy's built-in
`search_web` cannot be disabled up front. Treat that refusal as a reason to skip Agy and move to
the reviewer row's second fallback while preserving `--no-tools` / `--no-web-search`.

`autoreview --engine agy` handles the full isolation boundary: TruffleHog secret scanning, isolated
auth-only `HOME`/`USERPROFILE`/`XDG_*` (preventing global/plugin hooks, plugins, and user MCP
servers from running), `AGY_CLI_DISABLE_AUTO_UPDATE=true`, environment scrubbing (preserving ADC
region/project vars while refusing unforwarded custom endpoints like `GOOGLE_GEMINI_BASE_URL`,
unverified home/gateway configurations, and unpreservable ADC files while ignoring ambient
`GEMINI_API_KEY` without explicit opt-in), an empty non-Git launch workspace, stdin NDJSON `stream-json` (zero argv
exposure), `--disable-slash-commands --sandbox` with Default-mode strict deny-all `--settings`
(never passing `--dangerously-skip-permissions`), and strict stream verification of
`permission_mode == "strict"` and tool outcomes.

If `autoreview` is not installed on the host, do **not** run an ad-hoc unisolated `agy` command on
untrusted code: skip the first fallback explicitly (recording that `autoreview` is not installed)
and fall through to the reviewer row's second fallback (or install `autoreview` first).

## Acceptance

The caller verifies the actual diff, focused tests, and any required independent review. A model
report is not proof. Preserve unrelated working-tree changes and stop if the executor overlaps a
file another agent still owns. Before editing or committing in that repository, check for a live
worker (`pgrep -fl "codex exec"`): a run whose deliverable is already in the tree can keep looping
and overwrite your fixes mid-review, so stop it once its output is verified.
