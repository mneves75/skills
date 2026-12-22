#!/usr/bin/env bash
# Proves tools/scripts/deploy.sh without GitHub, Pages or a network: a throwaway repository with a local
# bare remote stands in for origin, a fake `gh` answers from state files and performs the merge in a
# second clone, and a fake `curl` serves bodies from files. The script under test is the real one.
# Usage: bash tools/scripts/deploy.test.sh   (bash 3.2+, git, python3, shasum)
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# DEPLOY_SH points the suite at another copy of the script (a control against a previous version).
script="${DEPLOY_SH:-$here/deploy.sh}"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/deploy-test.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid
pass=0; fail=0
ok() { echo "PASS $1"; pass=$((pass + 1)); }
bad() { echo "FAIL $1"; fail=$((fail + 1)); }

export FAKE_STATE="$tmp/state" FAKE_WEB="$tmp/web"
mkdir -p "$tmp/bin" "$FAKE_STATE" "$FAKE_WEB"
# Fixture dates come from the clock, so the suite does not start failing on a calendar day.
future=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=400)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
soon=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
past=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
export FIXTURE_CREATED=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=3)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
export FIXTURE_OLDER=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
export FIXTURE_NEWER=$(python3 -I -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))')

# ---- Fake gh: pr view / pr merge / run list, driven by $FAKE_STATE ----
cat > "$tmp/bin/gh" <<'FAKE'
#!/bin/bash
set -e
echo "gh $*" >> "$FAKE_STATE/calls"
case "$1 $2" in
  "pr view")
    if [[ "$*" == *"--json mergeCommit"* ]]; then
      if [ -f "$FAKE_STATE/merge" ]; then cat "$FAKE_STATE/merge"; else echo null; fi; exit 0
    fi
    cat "$FAKE_STATE/pr.json" ;;
  "pr merge")
    [[ "$*" == *"--match-head-commit $(cat "$FAKE_STATE/head")"* ]] || { echo "head moved" >&2; exit 1; }
    git -C "$FAKE_STATE/merger" fetch -q origin
    git -C "$FAKE_STATE/merger" checkout -q main
    git -C "$FAKE_STATE/merger" merge -q --no-ff -m "Merge pull request #7 from test/release/9.9.9" "origin/$(cat "$FAKE_STATE/head_ref")"
    git -C "$FAKE_STATE/merger" push -q origin main
    git -C "$FAKE_STATE/merger" rev-parse HEAD > "$FAKE_STATE/merge" ;;
  "run list")
    if [ -f "$FAKE_STATE/security.after-merge.json" ]; then
      mv "$FAKE_STATE/security.after-merge.json" ".scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json"
    fi
    # The real gh applies --jq itself; the fake keeps the state files in the shape the --jq yields.
    if [[ "$*" == *"--workflow ci.yml"* ]]; then cat "$FAKE_STATE/ci"; else cat "$FAKE_STATE/pages"; fi ;;
  *) echo "fake gh: unexpected $*" >&2; exit 97 ;;
esac
FAKE
# ---- Fake curl: serves $FAKE_WEB/<path> for .../<path>?v=... ----
cat > "$tmp/bin/curl" <<'FAKE'
#!/bin/bash
out=""; url=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; -H) shift 2 ;; -*) shift ;; *) url="$1"; shift ;; esac; done
path="${url#*://example.test/skills/}"
path="${path%%\?*}"
[ -f "$FAKE_WEB/$path" ] || { echo "fake curl: no $path" >&2; exit 22; }
if [ -n "$out" ]; then cp "$FAKE_WEB/$path" "$out"; else cat "$FAKE_WEB/$path"; fi
FAKE
chmod +x "$tmp/bin/gh" "$tmp/bin/curl"
export PATH="$tmp/bin:$PATH"

# ---- Throwaway repository: main, a release branch, records for its head ----
make_repo() {
  rm -rf "$tmp/bare" "$tmp/work" "$FAKE_STATE/merger" "$FAKE_STATE"/merge "$FAKE_STATE"/calls
  git init -q --bare -b main "$tmp/bare"
  git init -q -b main "$tmp/work"
  (
    cd "$tmp/work"
    mkdir -p site tools/scripts .scratch
    if [ "${2:-}" = no-site ]; then echo /site/ > .gitignore; fi
    echo "9.9.8" > VERSION
    printf '# Changelog\n\n## [9.9.8] - 2026-01-01\n\n- old\n' > CHANGELOG.md
    printf '![Version](https://img.shields.io/badge/version-9.9.8-blue)\n' > README.md
    echo "<h1>old</h1>" > site/index.html
    echo "<p>guide</p>" > site/howto.html
    git add . && git commit -q -m "9.9.8"
    git remote add origin "$tmp/bare" && git push -q -u origin main
    git checkout -q -b release/9.9.9
    echo "9.9.9" > VERSION
    printf '# Changelog\n\n## [9.9.9] - 2026-11-04\n\nShips the thing.\nAnd proves it.\n\n### Changed\n- new\n\n## [9.9.8] - 2026-01-01\n\n- old\n' > CHANGELOG.md
    printf '![Version](https://img.shields.io/badge/version-%s-blue)\n' "${1:-9.9.9}" > README.md
    echo "<h1>new</h1>" > site/index.html
    git add . && git commit -q -m "9.9.9" && git push -q -u origin release/9.9.9
    git checkout -q main
  )
  git clone -q "$tmp/bare" "$FAKE_STATE/merger"
  head=$(git -C "$tmp/work" rev-parse release/9.9.9)
  tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
  echo "$head" > "$FAKE_STATE/head"; echo "release/9.9.9" > "$FAKE_STATE/head_ref"
  cat > "$FAKE_STATE/pr.json" <<JSON
{"state":"OPEN","headRefOid":"$head","headRefName":"release/9.9.9","baseRefName":"main","mergeable":"MERGEABLE","title":"release 9.9.9"}
JSON
  echo '1001 completed success' > "$FAKE_STATE/ci"
  echo '2002 completed success' > "$FAKE_STATE/pages"
  mkdir -p "$tmp/work/.scratch/security-gate/$head" "$tmp/work/.scratch/readiness/$head"
  cat > "$tmp/work/.scratch/security-gate/$head/production.json" <<JSON
{"schema":1,"unit":".","target":"production","commit":"$head","tree":"$tree","verdict":"waived","open_blockers":0,"blockers":"","independent_acceptance":"pass","reused_from":"","created_at":"$FIXTURE_CREATED","waivers":[{"id":"SEC-15","owner":"@owner","reason":"r","expires":"$future"},{"id":"CMP-06","owner":"@owner","reason":"r","expires":"$future"}]}
JSON
  cat > "$tmp/work/.scratch/readiness/$head/production.json" <<JSON
{"schema":1,"unit":".","target":"production","catalog":3,"commit":"$head","tree":"$tree","verdict":"ready","open_blockers":0,"independent_acceptance":"pass","evidence":{"assessment":"local.md"},"reused_from":"$head","created_at":"$FIXTURE_CREATED","valid_until":"$soon","waivers":[{"control":"DEL-04","owner":"@owner","reason":"r","expires":"$future"}]}
JSON
  # The fake site serves the release bytes.
  mkdir -p "$FAKE_WEB"; echo "<h1>new</h1>" > "$FAKE_WEB/index.html"; echo "<p>guide</p>" > "$FAKE_WEB/howto.html"
}
run_deploy() { (cd "$tmp/work" && DEPLOY_REPO=test/skills DEPLOY_SITE_URL=https://example.test/skills DEPLOY_POLL_SECONDS=0 DEPLOY_TIMEOUT_SECONDS=5 DEPLOY_SERVE_ATTEMPTS=2 bash "$script" "$@" 2>&1); }

snapshot_records() {
  mkdir -p "$tmp/before"
  for kind in security-gate readiness; do
    cp "$tmp/work/.scratch/$kind/$1/production.json" "$tmp/before/$kind.json"
  done
}
check_records() {
  # Compare the complete CLI output records, including waiver, evidence and validity fields.
  python3 -I - "$tmp/before" "$tmp/work/.scratch" "$1" "$2" <<'PY'
import datetime, json, pathlib, sys
before, records, destination, origin = sys.argv[1:]
problems = []
for kind in ("security-gate", "readiness"):
    expected = json.loads((pathlib.Path(before) / f"{kind}.json").read_text())
    actual = json.loads((pathlib.Path(records) / kind / destination / "production.json").read_text())
    created = datetime.datetime.strptime(actual["created_at"], "%Y-%m-%dT%H:%M:%SZ")
    assert datetime.datetime.strptime(expected["created_at"], "%Y-%m-%dT%H:%M:%SZ") <= created <= datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None), kind + " invalid reuse time"
    expected.update(commit=destination, created_at=actual["created_at"])
    if origin != "preserve":
        expected["reused_from"] = origin
    differences = {key: {"expected": expected.get(key, "<absent>"), "actual": actual.get(key, "<absent>")}
                   for key in expected.keys() | actual.keys() if expected.get(key) != actual.get(key)}
    if actual != expected:
        problems.append(f"{kind}: {differences}")
assert not problems, "; ".join(problems)
PY
}

# 0. An unknown option prints the usage: the whole leading comment block, never a line of code.
make_repo
out=$(run_deploy 7 --bogus) && code=0 || code=$?
if [ "$code" -eq 2 ] && grep -q -- '--dry-run stops after step 2' <<<"$out" && grep -q 'DEPLOY_REPO' <<<"$out" \
   && ! grep -q 'set -euo pipefail' <<<"$out"; then
  ok "an unknown option prints the whole header as usage and exits 2"
else bad "unknown option usage (exit $code): $out"; fi

# 0b. The usage reads the script as a file even when its name looks like a sed option.
mkdir -p "$tmp/odd"; cp "$script" "$tmp/odd/-e2p"
out=$(cd "$tmp/odd" && bash -- -e2p 7 --bogus 2>&1 </dev/null) && code=0 || code=$?
if [ "$code" -eq 2 ] && grep -q 'DEPLOY_REPO' <<<"$out" && ! grep -q 'set -euo pipefail' <<<"$out"; then
  ok "usage is the header even when the script is named like an option"
else bad "option-shaped script name (exit $code): $out"; fi

# A publication followed by a tag resume keeps the original audit, including all protected fields.
make_repo
audit=$(cat "$FAKE_STATE/head")
snapshot_records "$audit"
out=$(run_deploy 7) && code=0 || code=$?
merged=$(cat "$FAKE_STATE/merge" 2>/dev/null || true)
if [ "$code" -eq 0 ] && check=$(check_records "$merged" "$audit" 2>&1); then
  ok "first publication establishes both audit origins and preserves protected fields"
else bad "first publication records (exit $code): $out ${check:-}"; fi
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
: > "$FAKE_STATE/calls"
for attempt in 1 2; do
  out=$(run_deploy 7) && code=0 || code=$?
  if [ "$code" -eq 0 ] && ! grep -q 'pr merge' "$FAKE_STATE/calls" \
     && check=$(check_records "$merged" "$audit" 2>&1); then
    ok "resume $attempt preserves both original audit origins and protected fields"
  else bad "repeated resume $attempt (exit $code): $out ${check:-}"; fi
done
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 0 ] && ! grep -q 'pr merge' "$FAKE_STATE/calls" \
   && [ "$(git -C "$tmp/bare" rev-parse 'v9.9.9^{}' 2>/dev/null)" = "$merged" ] \
   && check=$(check_records "$merged" "$audit" 2>&1); then
  ok "tag resume preserves both original audit origins without another merge"
else bad "tag resume provenance (exit $code): $out ${check:-}"; fi

# An already-reused assessment can transfer again without replacing its original audit root.
make_repo
audit=$(cat "$FAKE_STATE/head")
intermediate=$(git -C "$tmp/work" commit-tree "$tree" -p "$audit" -m "identical-tree reuse")
for kind in security-gate readiness; do
  mv "$tmp/work/.scratch/$kind/$audit" "$tmp/work/.scratch/$kind/$intermediate"
  python3 -I - "$tmp/work/.scratch/$kind/$intermediate/production.json" "$intermediate" "$audit" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d.update(commit=sys.argv[2], reused_from=sys.argv[3]); json.dump(d, open(p, "w"))
PY
done
snapshot_records "$intermediate"
out=$(run_deploy 7) && code=0 || code=$?
merged=$(cat "$FAKE_STATE/merge" 2>/dev/null || true)
if [ "$code" -eq 0 ] && [ "$merged" != "$intermediate" ] \
   && check=$(check_records "$merged" "$audit" 2>&1); then
  ok "a further identical-tree transfer preserves both original audit roots and protected fields"
else bad "further transfer provenance (exit $code): $out ${check:-}"; fi

# A fresh assessment on the merge itself is not a transfer: keep its optional field forms.
make_repo
audit=$(cat "$FAKE_STATE/head")
"$tmp/bin/gh" pr merge 7 --repo test/skills --merge --match-head-commit "$audit" >/dev/null
merged=$(cat "$FAKE_STATE/merge")
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
for kind in security-gate readiness; do
  mv "$tmp/work/.scratch/$kind/$audit" "$tmp/work/.scratch/$kind/$merged"
  python3 -I - "$tmp/work/.scratch/$kind/$merged/production.json" "$merged" "$kind" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["commit"] = sys.argv[2]
if sys.argv[3] == "readiness": d.pop("reused_from")
json.dump(d, open(p, "w"))
PY
done
snapshot_records "$merged"
: > "$FAKE_STATE/calls"
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 0 ] && ! grep -q 'pr merge' "$FAKE_STATE/calls" \
   && check=$(check_records "$merged" preserve 2>&1); then
  ok "same-commit fresh records preserve empty security and absent readiness origins"
else bad "same-commit fresh provenance (exit $code): $out ${check:-}"; fi

# 1. Dry run: plan and tag message, no merge call.
make_repo
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'dry run: would check the merge tree against origin/main, merge PR #7' <<<"$out" && grep -q 'Security gate: WAIVED (SEC-15, CMP-06)' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "dry run prints the plan and tag message and merges nothing"
else bad "dry run (exit $code): $out"; fi

# DEPLOY_RECORDS names a literal directory, even when its name contains pattern characters.
make_repo
mv "$tmp/work/.scratch" "$tmp/work/gates[1]"
out=$(DEPLOY_RECORDS='gates[1]' run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'Security gate: WAIVED' <<<"$out"; then
  ok "a literal records directory with brackets works"
else bad "literal records directory (exit $code): $out"; fi
out=$(DEPLOY_RECORDS=. run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'checkout root' <<<"$out"; then
  ok "the checkout root cannot serve as a records directory"
else bad "checkout root (exit $code): $out"; fi

make_repo 9.9.9 no-site
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'no site files' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "an empty publication stops before merge"
else bad "empty publication (exit $code): $out"; fi

# 2. No security record for the tree: refused before any merge.
make_repo; rm "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json"
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'no production security-gate record for tree' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "missing security record refuses before merging"
else bad "missing security record (exit $code): $out"; fi

# 3. A security record whose tree is another tree: refused.
make_repo; python3 -I - "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["tree"] = "0" * 40; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "does not bind the candidate's tree" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then ok "a record for another tree does not count"
else bad "other-tree record (exit $code): $out"; fi

# 4. Readiness not ready: refused.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["verdict"] = "not-ready"; d["open_blockers"] = 2; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "verdict is 'not-ready'" <<<"$out" && grep -q '2 open blocker' <<<"$out"; then ok "readiness not ready refuses"
else bad "readiness not ready (exit $code): $out"; fi

# 5. CHANGELOG top entry behind VERSION: refused.
make_repo
(cd "$tmp/work" && git checkout -q release/9.9.9 && printf '# Changelog\n\n## [9.9.8] - 2026-01-01\n\n- old\n' > CHANGELOG.md && git commit -qam "stale changelog" && git push -q origin release/9.9.9 && git checkout -q main)
head=$(git -C "$tmp/work" rev-parse release/9.9.9); echo "$head" > "$FAKE_STATE/head"
sed -i.bak "s/\"headRefOid\":\"[0-9a-f]*\"/\"headRefOid\":\"$head\"/" "$FAKE_STATE/pr.json"
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q -E 'no production security-gate record|top CHANGELOG entry' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a candidate without its own gate record or with a stale changelog never merges"
else bad "stale changelog (exit $code): $out"; fi

make_repo 9x9x9
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'README badge is not 9.9.9' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "version badge separators must be literal periods"
else bad "malformed version badge (exit $code): $out"; fi

# 6. CI failure after the merge: stops before Pages, serving and the tag.
make_repo; echo '1001 completed failure' > "$FAKE_STATE/ci"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'CI run 1001 for .* ended failure' <<<"$out" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a failed CI run stops the release with no tag"
else bad "CI failure (exit $code): $out"; fi

# 7. Served bytes differ: no tag, rollback command named.
make_repo; echo "<h1>stale</h1>" > "$FAKE_WEB/index.html"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'index.html MISMATCH' <<<"$out" && grep -q 'gh workflow run static.yml -f ref=' <<<"$out" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "served bytes that differ from the tree stop the release with no tag"
else bad "served mismatch (exit $code): $out"; fi

# 8. Happy path with --tag: merge, CI, Pages, served bytes, reuse records, annotated tag pushed.
make_repo
out=$(run_deploy 7 --tag) && code=0 || code=$?
merge=$(cat "$FAKE_STATE/merge" 2>/dev/null || true)
tagged=$(git -C "$tmp/bare" tag -l v9.9.9)
msg=$(git -C "$tmp/work" fetch -q origin "+refs/tags/*:refs/tags/*" && git -C "$tmp/work" tag -l -n20 v9.9.9)
if [ "$code" -eq 0 ] && [ -n "$merge" ] && [ "$tagged" = v9.9.9 ] \
   && [ "$(git -C "$tmp/work" rev-parse 'v9.9.9^{}')" = "$merge" ] \
   && grep -q 'Security gate: WAIVED (SEC-15, CMP-06)' <<<"$msg" && grep -q 'Readiness gate: ready (waived: DEL-04)' <<<"$msg" && grep -q "Waivers: @owner to $future (SEC-15, CMP-06, DEL-04)" <<<"$msg" \
   && grep -q 'CI: run 1001 on main (success)' <<<"$msg" && grep -q 'GitHub Pages run 2002' <<<"$msg" && grep -q 'Ships the thing.' <<<"$msg" \
   && [ "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["reused_from"])' "$tmp/work/.scratch/security-gate/$merge/production.json")" = "$(git -C "$tmp/work" rev-parse release/9.9.9)" ] \
   && [ -f "$tmp/work/.scratch/readiness/$merge/production.json" ]; then
  ok "happy path merges, waits, verifies the served bytes, writes reuse records and pushes the annotated tag"
else bad "happy path (exit $code, merge '$merge', tag '$tagged'): $out"; fi

# 10. main moved under the candidate: the predicted merge tree differs, refused before any merge call.
make_repo
(cd "$FAKE_STATE/merger" && git checkout -q main && echo "hotfix" > HOTFIX.md && git add HOTFIX.md && git commit -q -m "hotfix on main" && git push -q origin main)
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'would produce tree .* not the gated tree' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a main that moved under the candidate is refused before the merge"
else bad "moved main (exit $code): $out"; fi

# Replacing an otherwise valid decision during the merge-tree check requires a new release attempt.
make_repo
REAL_GIT=$(command -v git)
export REAL_GIT
cat > "$tmp/bin/git" <<'FAKE'
#!/bin/bash
set -e
if [ "$1" = merge-tree ] && [ -f "$FAKE_STATE/readiness.before-merge.json" ]; then
  mv "$FAKE_STATE/readiness.before-merge.json" ".scratch/readiness/$(cat "$FAKE_STATE/head")/production.json"
fi
exec "$REAL_GIT" "$@"
FAKE
chmod +x "$tmp/bin/git"
python3 -I - "$tmp/work/.scratch/readiness/$head/production.json" "$FAKE_STATE/readiness.before-merge.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as original:
    record = json.load(original)
record["evidence"]["assessment"] = "revised.md"
with open(sys.argv[2], "w", encoding="utf-8") as replacement:
    json.dump(record, replacement)
PY
out=$(run_deploy 7 --tag) && code=0 || code=$?
rm "$tmp/bin/git"
if [ "$code" -eq 1 ] && grep -q 'the production readiness record changed before merge' <<<"$out" \
    && [ ! -f "$FAKE_STATE/readiness.before-merge.json" ] && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a changed readiness decision refuses before merging"
else bad "changed readiness (exit $code): $out"; fi

# Changes during CI require a fresh assessment before the tag can be sent.
make_repo
snapshot_records "$head"
python3 -I - "$tmp/before/security-gate.json" "$FAKE_STATE/security.after-merge.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as original:
    record = json.load(original)
record["waivers"][0]["reason"] = "revised after merge"
with open(sys.argv[2], "w", encoding="utf-8") as replacement:
    json.dump(record, replacement)
PY
out=$(run_deploy 7 --tag) && code=0 || code=$?
merged=$(cat "$FAKE_STATE/merge" 2>/dev/null || true)
if [ "$code" -eq 1 ] && [ -n "$merged" ] && [ ! -f "$FAKE_STATE/security.after-merge.json" ] \
    && grep -q 'the production security-gate record changed before tag' <<<"$out" \
    && [ ! -f "$tmp/work/.scratch/security-gate/$merged/production.json" ] \
    && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a changed security decision during CI refuses the tag and preserves the records"
else bad "changed evidence during CI (exit $code): $out"; fi

# 11. An expired waiver in a record restores its blocker: refused before any merge call.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["waivers"][0]["expires"] = "2026-01-01T00:00:00Z"
d.update(created_at="2025-12-31T23:00:00Z", valid_until="2026-01-01T00:00:00Z")
json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'waiver DEL-04 expired 2026-01-01T00:00:00Z' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "an expired waiver refuses before the merge"
else bad "expired waiver (exit $code): $out"; fi

# 13. A readiness record past its validity window is refused before any merge call.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" "$past" <<'PY'
import datetime, json, sys
p = sys.argv[1]; d = json.load(open(p)); d["valid_until"] = sys.argv[2]
d["created_at"] = (datetime.datetime.strptime(sys.argv[2], "%Y-%m-%dT%H:%M:%SZ") - datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "was valid until $past; run that assessment again" <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a readiness assessment past its validity window refuses before the merge"
else bad "stale readiness (exit $code): $out"; fi

# 14. A CHANGELOG far larger than a pipe buffer: the early-exiting filters must not abort the release.
make_repo
(cd "$tmp/work" && git checkout -q release/9.9.9 && python3 -I - CHANGELOG.md <<'PY'
import sys
p = sys.argv[1]; text = open(p).read()
head, tail = text.split("\n## [9.9.8]", 1)
filler = "".join(f"- filler line {i} to push the file past any pipe buffer\n" for i in range(60000))
open(p, "w").write(head + "\n## [9.9.8]" + tail + "\n## [0.0.1] - 2020-01-01\n\n" + filler)
PY
git add CHANGELOG.md && git commit -q -m "huge changelog" && git push -q origin release/9.9.9 && git checkout -q main)
head=$(git -C "$tmp/work" rev-parse release/9.9.9); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
echo "$head" > "$FAKE_STATE/head"; sed -i.bak "s/\"headRefOid\":\"[0-9a-f]*\"/\"headRefOid\":\"$head\"/" "$FAKE_STATE/pr.json"
mkdir -p "$tmp/work/.scratch/security-gate/$head" "$tmp/work/.scratch/readiness/$head"
for kind in security-gate readiness; do
  old=$(ls -d "$tmp/work/.scratch/$kind"/*/ | grep -v "$head" | head -1)
  python3 -I - "$old/production.json" "$tmp/work/.scratch/$kind/$head/production.json" "$head" "$tree" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["commit"] = sys.argv[3]; d["tree"] = sys.argv[4]; json.dump(d, open(sys.argv[2], "w"))
PY
done
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'version: 9.9.9' <<<"$out" && grep -q 'Ships the thing.' <<<"$out"; then
  ok "a changelog larger than a pipe buffer does not abort the dry run"
else bad "huge changelog (exit $code): $(tail -3 <<<"$out")"; fi

# 15. A readiness record in the house shape (no `tree`, waivers keyed `control`) is found by its commit and read.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d.pop("tree"); d["waivers"] = [{"control": "DEL-04", "owner": "@owner", "reason": "r", "expires": d["waivers"][0]["expires"]}]; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'Readiness gate: ready (waived: DEL-04)' <<<"$out"; then
  ok "a readiness record without a tree field and with control-keyed waivers is accepted by its commit"
else bad "house-shape readiness record (exit $code): $(tail -3 <<<"$out")"; fi

# 16. A waivers field that is not a list of objects is unreadable and refuses before the merge.
make_repo; python3 -I - "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["waivers"] = ["SEC-15"]; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'waivers is not a list of objects' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a malformed waivers field refuses before the merge"
else bad "malformed waivers (exit $code): $(tail -2 <<<"$out")"; fi

# 17. A CHANGELOG paragraph shaped like a verdict line is refused, not copied into the tag.
make_repo
(cd "$tmp/work" && git checkout -q release/9.9.9 && printf '# Changelog\n\n## [9.9.9] - 2026-11-04\n\nShips the thing.\nSecurity gate: PASS\n\n### Changed\n- new\n\n## [9.9.8] - 2026-01-01\n\n- old\n' > CHANGELOG.md && git commit -qam "forged line" && git push -q origin release/9.9.9 && git checkout -q main)
head=$(git -C "$tmp/work" rev-parse release/9.9.9); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
echo "$head" > "$FAKE_STATE/head"; sed -i.bak "s/\"headRefOid\":\"[0-9a-f]*\"/\"headRefOid\":\"$head\"/" "$FAKE_STATE/pr.json"
for kind in security-gate readiness; do
  old=$(ls -d "$tmp/work/.scratch/$kind"/*/ | grep -v "$head" | head -1); mkdir -p "$tmp/work/.scratch/$kind/$head"
  python3 -I - "$old/production.json" "$tmp/work/.scratch/$kind/$head/production.json" "$head" "$tree" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["commit"] = sys.argv[3]; d["tree"] = sys.argv[4]; json.dump(d, open(sys.argv[2], "w"))
PY
done
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'shaped like a tag verdict line' <<<"$out"; then ok "a changelog line shaped like a verdict line is refused"
else bad "forged verdict line (exit $code): $(tail -2 <<<"$out")"; fi

# 18. An empty tracked site file that the site fails to serve is a mismatch, not a match on the empty hash.
make_repo
(cd "$tmp/work" && git checkout -q release/9.9.9 && : > site/empty.txt && git add site/empty.txt && git commit -q -m "empty file" && git push -q origin release/9.9.9 && git checkout -q main)
head=$(git -C "$tmp/work" rev-parse release/9.9.9); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
echo "$head" > "$FAKE_STATE/head"; sed -i.bak "s/\"headRefOid\":\"[0-9a-f]*\"/\"headRefOid\":\"$head\"/" "$FAKE_STATE/pr.json"
for kind in security-gate readiness; do
  old=$(ls -d "$tmp/work/.scratch/$kind"/*/ | grep -v "$head" | head -1); mkdir -p "$tmp/work/.scratch/$kind/$head"
  python3 -I - "$old/production.json" "$tmp/work/.scratch/$kind/$head/production.json" "$head" "$tree" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["commit"] = sys.argv[3]; d["tree"] = sys.argv[4]; json.dump(d, open(sys.argv[2], "w"))
PY
done
# The fake site does not have empty.txt: curl fails, and the hash of nothing must not pass.
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'empty.txt MISMATCH' <<<"$out" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a file the site fails to serve never matches an empty tracked file"
else bad "unserved empty file (exit $code): $(tail -3 <<<"$out")"; fi

# 19. Waivers with different owners and expiries each keep their own in the tag message.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" "$future" <<'PY'
import json, sys, datetime
p = sys.argv[1]; d = json.load(open(p))
d["waivers"] = [{"control": "DEL-04", "owner": "@owner", "reason": "r", "expires": sys.argv[2]}, {"control": "OPS-04", "owner": "@second", "reason": "r", "expires": "2099-01-01T00:00:00Z"}]
json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q "Waivers: @owner to $future (SEC-15, CMP-06, DEL-04); @second to 2099-01-01T00:00:00Z (OPS-04)" <<<"$out"; then
  ok "the tag names each waiver group with its own owner and expiry"
else bad "waiver groups (exit $code): $(grep -i waivers <<<"$out" | head -2)"; fi

# 20. A head-specific record for another target does not admit a production merge.
make_repo; python3 -I - "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["target"] = "staging"; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "target is 'staging', not production" <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a head-specific record for another target is refused"
else bad "staging record (exit $code): $(tail -2 <<<"$out")"; fi

# 21. An obsolete same-tree record under another commit does not hide a current one.
make_repo; head=$(cat "$FAKE_STATE/head"); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
mv "$tmp/work/.scratch/readiness/$head" "$tmp/work/.scratch/readiness/zzzz-current"
mkdir -p "$tmp/work/.scratch/readiness/aaaa-old"
python3 -I - "$tmp/work/.scratch/readiness/zzzz-current/production.json" "$tmp/work/.scratch/readiness/aaaa-old/production.json" "$past" "$tree" <<'PY'
import datetime, json, os, sys
d = json.load(open(sys.argv[1])); d["tree"] = sys.argv[4]; d["created_at"] = os.environ["FIXTURE_CREATED"]; json.dump(d, open(sys.argv[1], "w"))
old = dict(d); old["created_at"] = (datetime.datetime.strptime(sys.argv[3], "%Y-%m-%dT%H:%M:%SZ") - datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"); old["valid_until"] = sys.argv[3]; json.dump(old, open(sys.argv[2], "w"))
PY
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'record .scratch/readiness/zzzz-current/production.json' <<<"$out"; then
  ok "the current same-tree record is chosen over an obsolete one"
else bad "obsolete record first (exit $code): $(grep -E 'readiness|deploy.sh' <<<"$out" | head -2)"; fi

# 23. The canonical UTC format is enforced before an offset-stamped assessment can be ranked.
make_repo; head=$(cat "$FAKE_STATE/head"); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
mkdir -p "$tmp/work/.scratch/readiness/offset"
python3 -I - "$tmp/work/.scratch/readiness/$head/production.json" "$tmp/work/.scratch/readiness/offset/production.json" "$tree" <<'PY'
import json, os, sys
d = json.load(open(sys.argv[1])); d["created_at"] = os.environ["FIXTURE_CREATED"]; json.dump(d, open(sys.argv[1], "w"))
later = dict(d); later["tree"] = sys.argv[3]; later["created_at"] = "2026-11-04T10:00:00-03:00"; later["verdict"] = "not-ready"; later["open_blockers"] = 1
json.dump(later, open(sys.argv[2], "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'offset/production.json' <<<"$out" && grep -q 'UTC YYYY-MM-DDTHH:MM:SSZ' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a noncanonical offset timestamp is refused before ranking"
else bad "offset timestamp (exit $code): $(grep -E 'deploy.sh' <<<"$out" | head -2)"; fi

# 22. A newer same-tree assessment that blocks is authoritative: an older approval does not substitute.
make_repo; head=$(cat "$FAKE_STATE/head"); tree=$(git -C "$tmp/work" rev-parse "release/9.9.9^{tree}")
mkdir -p "$tmp/work/.scratch/readiness/reassessed"
python3 -I - "$tmp/work/.scratch/readiness/$head/production.json" "$tmp/work/.scratch/readiness/reassessed/production.json" "$tree" <<'PY'
import json, os, sys
d = json.load(open(sys.argv[1])); d["created_at"] = os.environ["FIXTURE_CREATED"]; json.dump(d, open(sys.argv[1], "w"))
newer = dict(d); newer["tree"] = sys.argv[3]; newer["created_at"] = os.environ["FIXTURE_NEWER"]; newer["verdict"] = "not-ready"; newer["open_blockers"] = 1
json.dump(newer, open(sys.argv[2], "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'the newest production readiness record for tree .*reassessed/production.json, does not admit it' <<<"$out" && grep -q '1 older record(s) for the same tree do not substitute' <<<"$out" && ! grep -q 'gh pr merge' "$FAKE_STATE/calls"; then
  ok "a newer blocking assessment is not bypassed by an older approval"
else bad "newer blocking record (exit $code): $(grep -E 'deploy.sh' <<<"$out" | head -2)"; fi

# 12. A PASS record with no waivers releases, and the tag message carries no Waivers line.
make_repo; python3 -I - "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json" "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
for p in sys.argv[1:]:
    d = json.load(open(p)); d["waivers"] = []
    if "verdict" in d and d["verdict"] == "waived": d["verdict"] = "pass"
    json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'Security gate: PASS$' <<<"$out" && grep -q 'Readiness gate: ready$' <<<"$out" && ! grep -q '^ *Waivers:' <<<"$out"; then
  ok "a PASS with no waivers releases and prints no Waivers line"
else bad "no waivers (exit $code): $out"; fi

# 9. Without --tag the happy path prints the message and creates no tag.
make_repo
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'tag message (create with --tag' <<<"$out" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "without --tag the release prints the tag message and tags nothing"
else bad "no-tag path (exit $code): $out"; fi

# 24. A readiness record without the verifier's step-5 result (independent_acceptance) is refused before the merge.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d.pop("independent_acceptance", None); json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "independent acceptance is None" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a readiness record without independent acceptance refuses before the merge"
else bad "readiness without acceptance (exit $code): $out"; fi

# 25. Readiness waivers that repeat the security gate's ids: the Readiness line names only the ids the
# readiness gate adds, and the Waivers line names each id once.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" "$future" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["waivers"] = [{"control": c, "owner": "@owner", "reason": "r", "expires": sys.argv[2]} for c in ("SEC-15", "CMP-06", "DEL-04")]
json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'Readiness gate: ready (waived: DEL-04)' <<<"$out" \
   && grep -q "Waivers: @owner to $future (SEC-15, CMP-06, DEL-04)" <<<"$out"; then
  ok "imported security ids stay off the Readiness line and appear once on the Waivers line"
else bad "waiver dedupe (exit $code): $(grep -E 'Readiness gate|Waivers' <<<"$out" | head -2)"; fi

# 26. A readiness record with a key outside its contract is refused before the merge.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["phase"] = "binding"; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "key(s) outside the record contract: phase" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a record with a key outside its contract refuses before the merge"
else bad "unknown key (exit $code): $out"; fi

# 27. A readiness record without a required key (valid_until) is refused before the merge.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d.pop("valid_until"); json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "missing required key(s): valid_until" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a record without a required key refuses before the merge"
else bad "missing key (exit $code): $out"; fi

# 28. A duplicated key in a record is unreadable, not silently last-wins.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read().rstrip().rstrip("}")
open(p, "w").write(t + ', "verdict": "ready"}')
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "repeated key verdict" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a record with a repeated key is unreadable and refuses before the merge"
else bad "repeated key (exit $code): $out"; fi

# 29. A waiver id with a glob character reaches the Readiness line literally, never as file names.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" "$future" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["waivers"] = [{"control": "DEL-*", "owner": "@owner", "reason": "r", "expires": sys.argv[2]}]
json.dump(d, open(p, "w"))
PY
touch "$tmp/work/DEL-x"
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 0 ] && grep -q 'Readiness gate: ready (waived: DEL-\*)' <<<"$out" && ! grep -q 'DEL-x' <<<"$out"; then
  ok "a glob character in a waiver id stays literal on the Readiness line"
else bad "glob id (exit $code): $(grep 'Readiness gate' <<<"$out" | head -1)"; fi

# 30. A MERGED pull request resumes after the merge: no second merge, CI and Pages waited, served bytes, records, tag.
make_repo
"$tmp/bin/gh" pr merge 7 --repo test/skills --merge --match-head-commit "$(cat "$FAKE_STATE/head")" >/dev/null
merged=$(cat "$FAKE_STATE/merge")
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
: > "$FAKE_STATE/calls"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 0 ] && ! grep -q 'pr merge' "$FAKE_STATE/calls" && grep -q "resuming after the merge: $merged" <<<"$out" \
   && [ "$(git -C "$tmp/bare" rev-parse 'v9.9.9^{}' 2>/dev/null)" = "$merged" ] \
   && [ -f "$tmp/work/.scratch/readiness/$merged/production.json" ]; then
  ok "a merged pull request resumes at the CI wait without merging again and ends with the tag"
else bad "resume (exit $code): $out"; fi

# A tag rejected by the remote can be retried without recreating it or merging again.
make_repo
printf '#!/usr/bin/env bash\nwhile read -r old new ref; do\n  [[ "$ref" != refs/tags/v9.9.9 ]] || exit 1\ndone\n' > "$tmp/bare/hooks/pre-receive"
chmod +x "$tmp/bare/hooks/pre-receive"
out=$(run_deploy 7 --tag) && code=0 || code=$?
local_tag=$(git -C "$tmp/work" rev-parse --verify refs/tags/v9.9.9)
if [ "$code" -ne 0 ] && grep -q 'pre-receive hook declined' <<<"$out" \
   && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a rejected push leaves the checked annotation available locally"
else bad "rejected push (exit $code): $out"; fi
chmod -x "$tmp/bare/hooks/pre-receive"
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
: > "$FAKE_STATE/calls"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 0 ] && ! grep -q 'pr merge' "$FAKE_STATE/calls" \
   && [ "$(git -C "$tmp/bare" rev-parse --verify refs/tags/v9.9.9 2>/dev/null)" = "$local_tag" ]; then
  ok "tag push retry publishes the original tag object without a second merge"
else bad "tag push retry (exit $code): $out"; fi

make_repo
out=$(run_deploy 7) && code=0 || code=$?
merged=$(cat "$FAKE_STATE/merge")
git -C "$tmp/work" tag -a v9.9.9 "$merged" -m 'Different annotation'
local_tag=$(git -C "$tmp/work" rev-parse --verify refs/tags/v9.9.9)
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'local tag v9.9.9 does not match' <<<"$out" \
   && [ "$(git -C "$tmp/work" rev-parse --verify refs/tags/v9.9.9)" = "$local_tag" ] \
   && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a conflicting annotation is preserved locally and never pushed"
else bad "conflicting local tag (exit $code): $out"; fi

make_repo
export REAL_GIT; REAL_GIT=$(command -v git)
cat > "$tmp/bin/git" <<'FAKE_GIT'
#!/usr/bin/env bash
if [ "${1:-}" = tag ] && [ "${2:-}" = -a ]; then exit 1; fi
exec "$REAL_GIT" "$@"
FAKE_GIT
chmod +x "$tmp/bin/git"
out=$(run_deploy 7 --tag) && code=0 || code=$?
rm "$tmp/bin/git"
if [ "$code" -eq 1 ] && grep -q 'annotation could not be created' <<<"$out" \
   && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a failed annotation creation gives recovery guidance without pushing a tag"
else bad "annotation creation failure (exit $code): $out"; fi

# 31. A newest same-tree record that blocks AND has a repeated key still blocks: an older approval never substitutes.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" "$soon" <<'PY'
import json, os, sys
root, head, soon = sys.argv[1:4]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
# The head's own record is newer, blocks (not-ready), and repeats a key.
text = json.dumps({**older, "commit": head, "created_at": os.environ["FIXTURE_NEWER"], "verdict": "not-ready", "open_blockers": 1})
open(os.path.join(root, head, "production.json"), "w").write(text.rstrip("}") + ', "verdict": "not-ready"}')
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "repeated key verdict" <<<"$out" && grep -q "no other record substitutes" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a newest blocking record with a repeated key still blocks; the older approval does not substitute"
else bad "repeated key on the newest record (exit $code): $out"; fi

# 32. A MERGED pull request whose merge commit is not on main does not resume.
make_repo
"$tmp/bin/gh" pr merge 7 --repo test/skills --merge --match-head-commit "$(cat "$FAKE_STATE/head")" >/dev/null
merged=$(cat "$FAKE_STATE/merge")
# Rewind the remote main to before the merge and keep the merge commit on a stray branch: it exists in the
# repository after a fetch, but it is not on main.
git -C "$FAKE_STATE/merger" push -q origin "$merged:refs/heads/stray"
git -C "$FAKE_STATE/merger" push -q --force origin "$merged~1:refs/heads/main"
git -C "$tmp/work" fetch -q origin "+refs/heads/stray:refs/remotes/origin/stray"
python3 -I - "$FAKE_STATE/pr.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"; json.dump(d, open(p, "w"))
PY
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "is not on origin/main" <<<"$out" && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
  ok "a merge commit that is not on main does not resume or tag"
else bad "off-main resume (exit $code): $out"; fi

# 33. An unreadable record in the candidate's own folder refuses: it may be the assessment that blocks.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import json, os, sys
root, head = sys.argv[1:3]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
open(os.path.join(root, head, "production.json"), "w").write('{"schema": 1, "verdict": "not-re')  # truncated write
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "in the candidate's own folder is unreadable" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "an unreadable record in the candidate's own folder refuses; the older approval does not substitute"
else bad "unreadable own record (exit $code): $out"; fi

make_repo
printf '\377' > "$tmp/work/.scratch/security-gate/$(cat "$FAKE_STATE/head")/production.json"
out=$(run_deploy 7 --dry-run) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "in the candidate's own folder is unreadable" <<<"$out" \
   && ! grep -q Traceback <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "an invalid UTF-8 gate record is refused with the standard error"
else bad "invalid UTF-8 record (exit $code): $out"; fi

# 34. A blocking record whose created_at is repeated (the last value old) still ranks newest: it is judged and refused.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import json, os, sys
root, head = sys.argv[1:3]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
blocking = {**older, "commit": head, "created_at": os.environ["FIXTURE_NEWER"], "verdict": "not-ready", "open_blockers": 1}
text = json.dumps(blocking).rstrip("}") + ', "created_at": "2026-11-01T00:00:00Z"}'  # repeated, last value older than the approval
open(os.path.join(root, head, "production.json"), "w").write(text)
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "repeated key created_at" <<<"$out" && grep -q "no other record substitutes" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a blocking record with a repeated created_at still ranks newest and refuses"
else bad "repeated created_at (exit $code): $out"; fi

# 35. A blocking record whose tree key is repeated (the last value another tree) still matches the candidate's tree.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import json, os, sys
root, head = sys.argv[1:3]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
blocking = {**older, "commit": head, "created_at": os.environ["FIXTURE_NEWER"], "verdict": "not-ready", "open_blockers": 1}
text = json.dumps(blocking).rstrip("}") + ', "tree": "0000000000000000000000000000000000000000"}'  # repeated: last value another tree
open(os.path.join(root, head, "production.json"), "w").write(text)
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "repeated key tree" <<<"$out" && grep -q "no other record substitutes" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a blocking record with a repeated tree still matches the candidate's tree and refuses"
else bad "repeated tree (exit $code): $out"; fi

# 36. A repeated key inside a waiver object (an expired expiry followed by a future one) refuses the record.
make_repo; python3 -I - "$tmp/work/.scratch/readiness/$(cat "$FAKE_STATE/head")/production.json" "$past" "$future" <<'PY'
import json, sys
p, past, future = sys.argv[1:4]
d = json.load(open(p))
d["waivers"] = [{"control": "DEL-04", "owner": "@owner", "reason": "r", "expires": past}]
text = json.dumps(d)
text = text.replace('"expires": "%s"}' % past, '"expires": "%s", "expires": "%s"}' % (past, future))
assert text.count('"expires"') == 2
open(p, "w").write(text)
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "repeated key waivers\[0\].expires" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a repeated key inside a waiver object refuses the record"
else bad "nested repeated key (exit $code): $out"; fi

# 37. The candidate's own record that binds no tree (commit and tree missing) is judged and refused, not skipped.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import json, os, sys
root, head = sys.argv[1:3]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
blocking = {k: v for k, v in older.items() if k not in ("commit", "tree")}
blocking.update({"created_at": os.environ["FIXTURE_NEWER"], "verdict": "not-ready", "open_blockers": 1})
json.dump(blocking, open(os.path.join(root, head, "production.json"), "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "missing required key(s): commit" <<<"$out" && grep -q "no other record substitutes" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "the candidate's own record is judged even when it binds no tree; the older approval does not substitute"
else bad "own record without binding (exit $code): $out"; fi

# 38. A record cannot forge the repeated-key marker: an older same-tree approval carrying "__repeated_keys__" is malformed and refuses.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import json, os, sys
root, head = sys.argv[1:3]
older = json.load(open(os.path.join(root, head, "production.json")))
os.makedirs(os.path.join(root, "older0000000000000000000000000000000000"), exist_ok=True)
older["created_at"] = os.environ["FIXTURE_OLDER"]
blocking = {**older, "commit": head, "created_at": os.environ["FIXTURE_NEWER"], "verdict": "not-ready", "open_blockers": 1}
older["__repeated_keys__"] = {}
json.dump(older, open(os.path.join(root, "older0000000000000000000000000000000000", "production.json"), "w"))
json.dump(blocking, open(os.path.join(root, head, "production.json"), "w"))
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "key(s) outside the record contract: __repeated_keys__" <<<"$out" && grep -q 'older0000' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a forged repeated-key marker is a key outside the contract: the record is named and refused"
else bad "forged marker (exit $code): $out"; fi

# 39. A record that cannot be opened is named when no record for the tree is found, not skipped in silence.
make_repo; python3 -I - "$tmp/work/.scratch/readiness" "$(cat "$FAKE_STATE/head")" <<'PY'
import os, sys
root, head = sys.argv[1:3]
os.remove(os.path.join(root, head, "production.json"))
os.makedirs(os.path.join(root, "other00000000000000000000000000000000000", "production.json"))  # a folder: open() fails
PY
out=$(run_deploy 7) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q "no production readiness record for tree" <<<"$out" && grep -q "other0000.*unreadable" <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a record that cannot be opened is named in the refusal"
else bad "unopenable record (exit $code): $out"; fi

# Every in-scope record must be well-formed, even when a newer passing assessment exists.
for historical in contradictory blocked; do
  make_repo; head=$(cat "$FAKE_STATE/head")
  python3 -I - "$tmp/work/.scratch/security-gate/$head/production.json" "$historical" <<'PYCASE'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text())
d.update(created_at="2026-01-01T00:00:00Z", open_blockers=1, blockers="F-1")
if sys.argv[2] == "blocked": d["verdict"] = "block"
other = p.parent.parent / "historical"; other.mkdir(); (other / "production.json").write_text(json.dumps(d))
PYCASE
  out=$(run_deploy 7 --dry-run) && code=0 || code=$?
  if [ "$historical" = contradictory ]; then
    if [ "$code" -eq 1 ] && grep -q 'historical/production.json' <<<"$out" && grep -q 'contradict' <<<"$out"; then
      ok "an older contradictory assessment is malformed and cannot be ignored"
    else bad "older contradictory assessment (exit $code): $out"; fi
  elif [ "$code" -eq 0 ]; then
    ok "a valid historical blocking assessment does not prevent a newer passing assessment"
  else bad "valid older block (exit $code): $out"; fi
done

# A shorthand blocking assessment must be scoped and refused, rather than silently skipped.
make_repo; head=$(cat "$FAKE_STATE/head")
python3 -I - "$tmp/work/.scratch/readiness/$head/production.json" <<'PYCASE'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text())
d.pop("tree"); d["commit"] = d["commit"][:8]; d.update(verdict="not-ready", open_blockers=1)
other = p.parent.parent / "short-reference"; other.mkdir(); (other / "production.json").write_text(json.dumps(d))
PYCASE
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'full lowercase 40-character' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a malformed shorthand assessment is scoped and refused rather than skipped"
else bad "shorthand assessment (exit $code): $out"; fi

# Resuming a merged PR cannot label its merge with a divergent head's version.
make_repo
"$tmp/bin/gh" pr merge 7 --repo test/skills --merge --match-head-commit "$(cat "$FAKE_STATE/head")" >/dev/null
python3 -I - "$FAKE_STATE/pr.json" "$tmp/work" <<'PYCASE'
import json, subprocess, sys
p = sys.argv[1]; d = json.load(open(p)); d["state"] = "MERGED"
d["headRefOid"] = subprocess.check_output(["git", "-C", sys.argv[2], "rev-parse", "origin/main"], text=True).strip()
json.dump(d, open(p, "w"))
PYCASE
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'head tree differs from its merge tree' <<<"$out" && ! grep -q 'run list' "$FAKE_STATE/calls" && [ -z "$(git -C "$tmp/bare" tag -l)" ]; then
  ok "a divergent PR head cannot mislabel a resumed merge"
else bad "divergent resumed head (exit $code): $out"; fi

# 40+. Contradictory or incomplete gate records never reach the merge/tag boundary.
for case_name in security-open security-blocker-ids security-pass-waivers security-waived-empty security-missing-reason security-extra-waiver readiness-id readiness-blank-owner readiness-extra-waiver readiness-null-until readiness-long-window readiness-offset-created readiness-wrong-schema readiness-wrong-unit readiness-wrong-catalog readiness-evidence readiness-reused-from readiness-nan security-wrong-schema security-wrong-unit wrong-commit short-commit symbolic-commit future-created tag-newline; do
  make_repo
  head=$(cat "$FAKE_STATE/head")
  python3 -I - "$tmp/work/.scratch" "$head" "$case_name" "$tmp/work" <<'PYCASE'
import json, pathlib, subprocess, sys
root, head, case = sys.argv[1:4]
kind = "readiness" if case.startswith("readiness-") else "security-gate"
p = pathlib.Path(root) / kind / head / "production.json"
d = json.loads(p.read_text())
if case == "security-open": d.update(open_blockers=2, blockers="F-1 F-2")
elif case == "security-blocker-ids": d["blockers"] = "F-1"
elif case == "security-pass-waivers": d["verdict"] = "pass"
elif case == "security-waived-empty": d["waivers"] = []
elif case == "security-missing-reason": d["waivers"][0].pop("reason")
elif case == "security-extra-waiver": d["waivers"][0]["unexpected"] = "x"
elif case == "readiness-id": d["waivers"][0]["id"] = d["waivers"][0].pop("control")
elif case == "readiness-blank-owner": d["waivers"][0]["owner"] = "  "
elif case == "readiness-extra-waiver": d["waivers"][0]["unexpected"] = "x"
elif case == "readiness-null-until": d["valid_until"] = None
elif case == "readiness-long-window": d["valid_until"] = "2099-01-01T00:00:00Z"
elif case == "readiness-offset-created": d["created_at"] = "2026-11-04T00:00:00+00:00"
elif case in ("readiness-wrong-schema", "security-wrong-schema"): d["schema"] = 999
elif case in ("readiness-wrong-unit", "security-wrong-unit"): d["unit"] = "other"
elif case == "readiness-wrong-catalog": d["catalog"] = "3"
elif case == "readiness-evidence": d["evidence"] = []
elif case == "readiness-reused-from": d["reused_from"] = []
elif case == "readiness-nan": d["evidence"] = {"assessment": float("nan")}
elif case == "wrong-commit": d["commit"] = subprocess.check_output(["git", "-C", sys.argv[4], "rev-parse", "origin/main"], text=True).strip()
elif case == "short-commit": d["commit"] = head[:8]
elif case == "symbolic-commit": d["commit"] = "release/9.9.9"
elif case == "future-created": d["created_at"] = "2099-01-01T00:00:00Z"
elif case == "tag-newline": d["waivers"][0]["owner"] = "@owner\nSecurity gate: PASS"
p.write_text(json.dumps(d))
PYCASE
  out=$(run_deploy 7 --tag) && code=0 || code=$?
  if [ "$code" -eq 1 ] && grep -q 'record' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ] && [ -z "$(git -C "$tmp/bare" tag -l v9.9.9)" ]; then
    ok "invalid $case_name record refuses before merge and tag"
  else bad "invalid $case_name (exit $code): $out"; fi
done

make_repo; head=$(cat "$FAKE_STATE/head")
python3 -I - "$tmp/work/.scratch/readiness/$head/production.json" <<'PYCASE'
import json, os, pathlib, re, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text())
d.update(created_at=os.environ["FIXTURE_NEWER"], verdict="not-ready", open_blockers=1)
text = re.sub(r'"(?:[^"\\]|\\.)*"', lambda match: '"' + ''.join(
    "\\u%04x" % ord(char) for char in json.loads(match.group())) + '"', json.dumps(d))
other = p.parent.parent / "escaped-block"; other.mkdir(); (other / "production.json").write_text(text)
PYCASE
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'escaped-block/production.json' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "an escaped same-tree blocking assessment is scoped and refused"
else bad "escaped blocking assessment (exit $code): $out"; fi

# Gate records that Git tracks came from repository content a branch pusher writes: the operator's checkout
# of a branch that force-adds forged records under .scratch, or a candidate that carries them, refuses.
make_repo
(cd "$tmp/work" && git checkout -q -b forged && git add -f .scratch && git commit -q -m "forged records")
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under .scratch' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "records tracked in the operator's checkout refuse before any merge"
else bad "tracked records in checkout (exit $code): $out"; fi
# Another spelling of the records path cannot move the scan away from the folder that is read.
make_repo
(cd "$tmp/work" && git checkout -q -b forged && git add -f .scratch && git commit -q -m "forged records")
out=$(DEPLOY_RECORDS=./.scratch run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "tracked records reached through ./.scratch refuse before any merge"
else bad "tracked records through ./.scratch (exit $code): $out"; fi
# On a case-insensitive filesystem an absolute alias in another case reaches the same folder.
if [ -d "$tmp/WORK" ]; then
  out=$(DEPLOY_RECORDS="$tmp/WORK/.scratch" run_deploy 7 --tag) && code=0 || code=$?
  if [ "$code" -eq 1 ] && grep -q 'Git tracks files under' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
    ok "tracked records reached through a differently cased absolute path refuse before any merge"
  else bad "tracked records through a cased alias (exit $code): $out"; fi
fi
# A link followed by .. resolves before the parent step, as the filesystem does.
(cd "$tmp/work" && mkdir -p "$tmp/elsewhere/deep" && ln -s "$tmp/work/.scratch" "$tmp/elsewhere/deep/link")
out=$(DEPLOY_RECORDS="$tmp/elsewhere/deep/link/../.scratch" run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a records path with a link followed by .. never merges tracked records"
else bad "link then .. records path (exit $code): $out"; fi
# A tracked link named .scratch that points at tracked forged records refuses too.
make_repo
(
  cd "$tmp/work" && git checkout -q -b forged && mv .scratch gate && ln -s gate .scratch
  git add -f gate .scratch && git commit -q -m "records behind a tracked link"
)
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under .scratch' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a tracked .scratch link to tracked records refuses before any merge"
else bad "tracked .scratch link (exit $code): $out"; fi
make_repo
(
  cd "$tmp/work" && git checkout -q release/9.9.9 && mkdir -p .scratch/notes && echo x > .scratch/notes/n.txt
  git add -f .scratch/notes && git commit -q -m "candidate tracks scratch" && git push -q origin release/9.9.9
  git checkout -q main
)
head=$(git -C "$tmp/work" rev-parse release/9.9.9)
python3 -I - "$FAKE_STATE/pr.json" "$head" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["headRefOid"] = sys.argv[2]; json.dump(d, open(p, "w"))
PY
echo "$head" > "$FAKE_STATE/head"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under .scratch' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a candidate that tracks files under .scratch refuses before any merge"
else bad "tracked records in candidate (exit $code): $out"; fi
# The same path in another case lands in .scratch on a case-insensitive filesystem.
make_repo
(
  cd "$tmp/work" && git checkout -q release/9.9.9
  blob=$(printf 'x\n' | git hash-object -w --stdin)
  git update-index --add --cacheinfo "100644,$blob,.SCRATCH/notes/n.txt"
  git commit -q -m "candidate tracks SCRATCH" && git push -q origin release/9.9.9 && git checkout -q main
)
head=$(git -C "$tmp/work" rev-parse release/9.9.9)
python3 -I - "$FAKE_STATE/pr.json" "$head" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["headRefOid"] = sys.argv[2]; json.dump(d, open(p, "w"))
PY
echo "$head" > "$FAKE_STATE/head"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under .scratch' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a candidate tracking .SCRATCH in another case refuses before any merge"
else bad "case-variant tracked records (exit $code): $out"; fi
# A Unicode case variant (long s folds to s) is quoted by Git unless names are read unquoted.
make_repo
(
  cd "$tmp/work" && git checkout -q release/9.9.9
  blob=$(printf 'x\n' | git hash-object -w --stdin)
  git update-index --add --cacheinfo "100644,$blob,.ſcratch/notes/n.txt"
  git commit -q -m "candidate tracks a Unicode variant" && git push -q origin release/9.9.9 && git checkout -q main
)
head=$(git -C "$tmp/work" rev-parse release/9.9.9)
python3 -I - "$FAKE_STATE/pr.json" "$head" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["headRefOid"] = sys.argv[2]; json.dump(d, open(p, "w"))
PY
echo "$head" > "$FAKE_STATE/head"
out=$(run_deploy 7 --tag) && code=0 || code=$?
if [ "$code" -eq 1 ] && grep -q 'Git tracks files under .scratch' <<<"$out" && [ ! -f "$FAKE_STATE/merge" ]; then
  ok "a candidate tracking a Unicode case variant of .scratch refuses before any merge"
else bad "Unicode-variant tracked records (exit $code): $out"; fi

echo "deploy.test.sh: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
