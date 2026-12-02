#!/usr/bin/env bash
# Proves the guards of the reference release.sh and verify-live.sh without a network or a Cloudflare
# account. Each case builds a throwaway Git repository with a local bare remote, installs both reference
# scripts with fake values in place of their placeholders, and runs them against fake `wrangler`, `npm`,
# `node` and `curl` programs on PATH. The scripts themselves are real; only the programs they call at the
# edge are fake. A fake `curl` serves bodies from files, so no server runs and nothing leaves the machine.
#
# Usage: bash release-guards.test.sh        (needs bash 3.2+, git, sed, awk, tr, python3)
# Run it from a checkout of the skill; it reads release.sh and verify-live.sh beside itself.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/release-guards.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT

# Keep the owner's Git configuration (signing, hooks, aliases) out of the throwaway repositories.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid

STAGING_URL="https://staging.example.test"
PRODUCTION_URL="https://app.example.test"
ACCOUNT="example-account-id"

export FAKE_STATE="$tmp/state" FAKE_WEB="$tmp/web"
mkdir -p "$tmp/bin" "$FAKE_STATE" "$FAKE_WEB"
export FAKE_ACCOUNT="$ACCOUNT" FAKE_SECRETS="API_TOKEN" FAKE_NODE_VERSION="v22.11.0" FAKE_FAIL_GATE=""
export VERIFY_LIVE_ATTEMPTS=1 VERIFY_LIVE_DELAY=1
REAL_CP="$(command -v cp)"
export REAL_CP FAKE_SWAP_RECORD=""
REAL_DATE="$(command -v date)"
export REAL_DATE FAKE_NOW="" FAKE_AFTER_BUILD=""

# ---- Fake programs ----
cat > "$tmp/bin/date" <<'FAKE'
#!/bin/bash
if [ "$*" = '-u +%Y-%m-%dT%H:%M:%SZ' ] && [ -n "$FAKE_NOW" ]; then
  if [ -n "$FAKE_AFTER_BUILD" ] && [ -f "$FAKE_STATE/build-finished" ]; then
    echo "$FAKE_AFTER_BUILD"
  else echo "$FAKE_NOW"; fi
else "$REAL_DATE" "$@"; fi
FAKE
cat > "$tmp/bin/cp" <<'FAKE'
#!/bin/bash
"$REAL_CP" "$@" || exit $?
if [ -n "$FAKE_SWAP_RECORD" ] && [ "$1" -ef "$FAKE_SWAP_RECORD" ]; then
  "$REAL_CP" "$FAKE_SWAP_RECORD.replacement" "$FAKE_SWAP_RECORD"
  printf '%s\n' "$2" > "$FAKE_STATE/snapshot-path"
fi
FAKE
cat > "$tmp/bin/wrangler" <<'FAKE'
#!/bin/bash
echo "wrangler $*" >> "$FAKE_STATE/calls.log"
env=""; prev=""
for a in "$@"; do [ "$prev" = --env ] && env="$a"; prev="$a"; done
live="$FAKE_STATE/live-$env"
case "$1" in
  whoami) echo "Account Name: test  Account ID: $FAKE_ACCOUNT" ;;
  deployments)
    v="ver-0"; [ -f "$live" ] && v="$(cat "$live")"
    printf '{\n  "id": "d1",\n  "versions": [\n    {\n      "version_id": "%s",\n      "percentage": 100\n    }\n  ]\n}\n' "$v" ;;
  secret)
    printf '['; sep=""
    for s in $FAKE_SECRETS; do printf '%s{"name":"%s","type":"secret_text"}' "$sep" "$s"; sep=","; done
    printf ']\n' ;;
  deploy)
    n=1; [ -f "$FAKE_STATE/count" ] && n=$(( $(cat "$FAKE_STATE/count") + 1 ))
    echo "$n" > "$FAKE_STATE/count"; echo "ver-$n" > "$live"; echo "Deployed ver-$n" ;;
  *) ;;
esac
FAKE
cat > "$tmp/bin/npm" <<'FAKE'
#!/bin/bash
echo "npm $*" >> "$FAKE_STATE/calls.log"
case "$1" in
  --version) echo "10.9.2" ;;
  run)
    [ "$2" = "$FAKE_FAIL_GATE" ] && { echo "gate $2 failed" >&2; exit 1; }
    [ "$2" != build ] || touch "$FAKE_STATE/build-finished" ;;
esac
exit 0
FAKE
cat > "$tmp/bin/node" <<'FAKE'
#!/bin/bash
echo "node $*" >> "$FAKE_STATE/calls.log"
[ "$1" = "--version" ] && echo "$FAKE_NODE_VERSION"
exit 0
FAKE
# curl: the body of a URL is the file named after it in $FAKE_WEB (scheme dropped, / ? & = as _); a
# sibling <name>.status sets the HTTP status (default 200). -f turns a status >= 400 into exit 22, and
# -w '%{http_code}' prints the status instead of the body.
cat > "$tmp/bin/curl" <<'FAKE'
#!/bin/bash
echo "curl $*" >> "$FAKE_STATE/calls.log"
url=""; fail=0; code=0; prev=""
for a in "$@"; do
  case "$a" in
    http://* | https://*) url="$a" ;;
    -*f*) case "$a" in --*) ;; *) fail=1 ;; esac ;;
  esac
  [ "$prev" = -w ] && code=1
  prev="$a"
done
key="$(printf '%s' "${url#*://}" | sed 's|[/?&=]|_|g')"
status=404; body=""
if [ -f "$FAKE_WEB/$key" ]; then
  status=200; [ -f "$FAKE_WEB/$key.status" ] && status="$(cat "$FAKE_WEB/$key.status")"; body="$(cat "$FAKE_WEB/$key")"
fi
if [ "$code" = 1 ]; then printf '%s' "$status"; exit 0; fi
if [ "$fail" = 1 ] && [ "$status" -ge 400 ]; then exit 22; fi
printf '%s\n' "$body"
FAKE
chmod +x "$tmp/bin/"*
export PATH="$tmp/bin:$PATH"

# ---- Helpers ----
failures=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; shift; [ "$#" -eq 0 ] || printf '    | %s\n' "$@"; failures=$((failures + 1)); }

# install_scripts <dir>: the reference scripts with their placeholders replaced, as an adopter would.
install_scripts() {
  mkdir -p "$1/scripts"
  for f in release.sh verify-live.sh; do
    sed -e "s|__STAGING_URL__|$STAGING_URL|g" -e "s|__PRODUCTION_URL__|$PRODUCTION_URL|g" \
      -e "s|__ACCOUNT_ID__|$ACCOUNT|g" -e "s|__REQUIRED_SECRETS__|API_TOKEN|g" \
      "$here/$f" > "$1/scripts/$f"
    chmod +x "$1/scripts/$f"
  done
}

# new_repo <name>: a clone on main with a bare origin, one pushed commit, version 1.2.3, a CHANGELOG entry
# and a runtime pin. Sets $work and $origin.
new_repo() {
  origin="$tmp/$1.git"; work="$tmp/$1"
  git init -q --bare "$origin"
  git --git-dir="$origin" symbolic-ref HEAD refs/heads/main
  git init -q "$work"
  (
    cd "$work"
    git checkout -q -b main
    git remote add origin "$origin"
    install_scripts "$work"
    printf '{\n  "name": "demo",\n  "version": "1.2.3",\n  "packageManager": "npm@10.9.2"\n}\n' > package.json
    printf '22.11.0\n' > .nvmrc
    printf '# Changelog\n\n## [1.2.3] - 2026-01-01\n\n- first\n' > CHANGELOG.md
    printf '.scratch/\n' > .gitignore
    git add -A
    git commit -q -m "init"
    git push -q origin main
  )
  : > "$FAKE_STATE/calls.log"; rm -f "$FAKE_STATE"/live-* "$FAKE_STATE/count"
  rm -rf "$FAKE_WEB"; mkdir -p "$FAKE_WEB"
  FAKE_SECRETS="API_TOKEN"; FAKE_NODE_VERSION="v22.11.0"; FAKE_FAIL_GATE=""; FAKE_SWAP_RECORD=""
  FAKE_NOW="2026-10-15T12:00:01Z"; FAKE_AFTER_BUILD=""; rm -f "$FAKE_STATE/build-finished"
  export FAKE_SECRETS FAKE_NODE_VERSION FAKE_FAIL_GATE
  write_readiness staging
  write_readiness production
}
head_sha() { git -C "$work" rev-parse HEAD; }
readiness_record() { printf '%s/.scratch/readiness/%s/%s.json' "$work" "$(head_sha)" "$1"; }
commit_push() {
  git -C "$work" add -A && git -C "$work" commit -q -m "$1" && git -C "$work" push -q origin main
  write_readiness staging
  write_readiness production
}
write_readiness() {
  mkdir -p "$work/.scratch/readiness/$(head_sha)"
  cat > "$(readiness_record "$1")" << JSON
{
  "schema": 1,
  "unit": ".",
  "target": "$1",
  "catalog": 3,
  "commit": "$(head_sha)",
  "verdict": "ready",
  "open_blockers": 0,
  "created_at": "2026-10-15T12:00:00Z",
  "valid_until": "2026-10-16T12:00:00Z",
  "independent_acceptance": "pass",
  "waivers": []
}
JSON
}
set_readiness_times() {
  python3 -I - "$1" "$2" "$3" <<'PYCASE'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); record = json.loads(p.read_text())
record.update(created_at=sys.argv[2], valid_until=sys.argv[3]); p.write_text(json.dumps(record, indent=2))
PYCASE
}

# serve <base url> <commit> <env>: the health page and the two controls of a healthy deployment.
serve() {
  local key
  key="$(printf '%s' "${1#*://}" | sed 's|[/?&=]|_|g')"
  printf '{"status":"ok","commit":"%s","version":"1.2.3","env":"%s"}' "$2" "$3" > "$FAKE_WEB/${key}_health"
  printf '{"items":[1]}' > "$FAKE_WEB/${key}_api_items"
  printf '{"error":"unauthorized"}' > "$FAKE_WEB/${key}_api_admin"
  printf '401' > "$FAKE_WEB/${key}_api_admin.status"
}

out=""; code=0
# run <release.sh args...>: in $work, stdin closed; sets $out and $code.
run() {
  code=0
  out="$(cd "$work" && "$BASH" scripts/release.sh "$@" 2>&1 < /dev/null)" || code=$?
}
# expect <name> <exit code> <text the output must contain> -- <args...>
expect() {
  local name="$1" want="$2" text="$3"; shift 4
  run "$@"
  if [ "$code" = "$want" ] && printf '%s\n' "$out" | grep -F -- "$text" > /dev/null; then pass "$name"
  else fail "$name (exit $code, wanted $want and \"$text\")" "$out"; fi
}
log_has() { grep -E -- "$1" "$FAKE_STATE/calls.log" > /dev/null; }
remote_tags() { git -C "$work" ls-remote --tags origin; }
check() { # <name> <command...>: passes when the command succeeds
  local name="$1"; shift
  if "$@"; then pass "$name"; else fail "$name" "$out"; fi
}
no_deploy() { ! log_has '^wrangler deploy( |$)'; }
no_build() { ! log_has '^npm (ci|run)' && ! log_has '^wrangler'; }
# release_json: the evidence file of the last release in $work, or nothing.
release_json() { find "$work/.scratch" -name release.json 2> /dev/null | head -1 || true; }
no_tags() { [ -z "$(remote_tags)" ] && [ -z "$(git -C "$work" tag)" ]; }

set_readiness_expiries() {
  awk -v first="$2" -v last="$3" '/"waivers":/ {
    waiver = "    {\n      \"control\": \"BR-02\",\n      \"owner\": \"@o\",\n      \"reason\": \"r\",\n      \"expires\": \"%s\"\n    }"
    printf "  \"waivers\": [\n" waiver ",\n" waiver "\n  ]\n", first, last
    next
  } { print }' "$1" > "$1.waivers"
  mv "$1.waivers" "$1"
}

# ==== The canonical producer record is accepted without rewriting its path or optional fields ====
new_repo canonical-record
sha="$(head_sha)"
python3 -I - "$(readiness_record staging)" "$(git -C "$work" rev-parse "$sha^{tree}")" <<'PYCASE'
import json, pathlib, sys
source = pathlib.Path(sys.argv[1]); record = json.loads(source.read_text())
record.update(tree=sys.argv[2], independent_acceptance="pass", evidence={"assessment": "local.md"}, reused_from=record["commit"])
source.write_text(json.dumps(record))
PYCASE
expect "canonical commit-scoped record and optional producer fields are accepted" 0 'readiness: ready' -- staging --check

# ==== Calendar validation for every timestamp source ====
for field in created_at valid_until expires; do
  for day in 2026-02-31 2026-04-31 2100-02-29 2028-02-29; do
    new_repo "calendar-$field-$day"
    record="$(readiness_record staging)"
    if [ "$day" = 2028-02-29 ]; then
      if [ "$field" = created_at ]; then
        set_readiness_times "$record" 2028-02-29T00:00:00Z 2028-03-01T00:00:00Z
        FAKE_NOW=2028-02-29T12:00:00Z
      else
        set_readiness_times "$record" 2028-02-28T00:00:00Z 2028-02-29T00:00:00Z
        FAKE_NOW=2028-02-28T12:00:00Z
      fi
    fi
    if [ "$field" = expires ]; then
      set_readiness_expiries "$record" "${day}T00:00:00Z" 9999-01-01T00:00:00Z
      problem='a readiness waiver has expired'
    else
      sed -i.bak "s/\"$field\": \"[^\"]*\"/\"$field\": \"${day}T00:00:00Z\"/" "$record"
      problem="$field"
    fi
    run staging --dry-run
    if [ "$day" = 2028-02-29 ]; then
      if [ "$code" = 0 ]; then pass "calendar accepts $field=$day"
      else fail "calendar accepts $field=$day (exit $code)" "$out"; fi
    elif [ "$code" = 1 ] && printf '%s' "$out" | grep -F "$problem" > /dev/null && no_build; then
      pass "calendar refuses $field=$day before build"
    else fail "calendar refuses $field=$day before build (exit $code)" "$out"; fi
  done
done

# ==== Expiry at the deploy boundary, without waiting for a real clock ====
for target_case in staging production; do
  for deadline_case in record boundary waiver-first waiver-last waived; do
    new_repo "deadline-$target_case-$deadline_case"
    serve "$STAGING_URL" "$(head_sha)" staging
    serve "$PRODUCTION_URL" "$(head_sha)" production
    if [ "$target_case" = production ]; then
      git -C "$work" tag -a v1.2.3-beta1 -m staged
      git -C "$work" push -q origin v1.2.3-beta1
    fi
    record="$(readiness_record "$target_case")"
    FAKE_NOW=2026-10-15T12:00:01Z
    FAKE_AFTER_BUILD=2026-10-15T12:00:03Z
    set_readiness_times "$record" 2026-10-15T12:00:00Z 2026-10-15T12:00:02Z
    case "$deadline_case" in
      record | boundary | waived)
        sed -i.bak 's/2026-10-16T12:00:00Z/2026-10-15T12:00:02Z/' "$record" ;;
      waiver-first) set_readiness_expiries "$record" 2026-10-15T12:00:02Z 9999-01-01T00:00:00Z ;;
      waiver-last) set_readiness_expiries "$record" 9999-01-01T00:00:00Z 2026-10-15T12:00:02Z ;;
    esac
    [ "$deadline_case" != boundary ] || FAKE_AFTER_BUILD=2026-10-15T12:00:02Z
    if [ "$deadline_case" = waived ]; then
      expect "$target_case waived readiness skips deploy deadline" 0 "Released" -- "$target_case" --yes --waive readiness=incident
    else
      run "$target_case" --yes
      if [ "$code" = 1 ] && printf '%s' "$out" | grep -F 'readiness record expired before deploy; run the readiness gate again' > /dev/null &&
        log_has '^npm run build$' && no_deploy && [ -z "$(release_json)" ]; then
        pass "$target_case refuses $deadline_case expiry after build before deploy"
      else fail "$target_case refuses $deadline_case expiry after build before deploy (exit $code)" "$out"; fi
    fi
  done
done

# ==== Readiness: refusal before installing, building, deploying or making a run directory ====
for defect in missing symlink directory malformed missing-key schema unit target catalog commit short-sha future expired verdict blockers timestamp duplicate waiver-scope invalid-created invalid-until expired-waiver malformed-waiver inline-waiver inline-escaped-waiver escaped-waiver nested-target packed-duplicate waiver-no-expiry waivers-null scratch-link readiness-link commit-link long-window null-until offset-created tree evidence reused-from early-waiver blank-owner flat-path; do
  new_repo "readiness-$defect"
  record="$(readiness_record staging)"
  serve "$STAGING_URL" "$(head_sha)" staging
  problem="$defect"
  case "$defect" in
    missing) rm "$record"; problem=missing ;;
    symlink) mv "$record" "$record.real"; ln -s "$record.real" "$record" ;;
    directory) rm "$record"; mkdir "$record"; problem=regular ;;
    malformed) sed -i.bak 's/"schema": 1/"schema": nope/' "$record"; problem='not JSON' ;;
    missing-key) sed -i.bak '/"catalog"/d' "$record"; problem=catalog ;;
    schema) sed -i.bak 's/"schema": 1/"schema": 2/' "$record" ;;
    unit) sed -i.bak 's/"unit": "."/"unit": "app"/' "$record" ;;
    target) sed -i.bak 's/"target": "staging"/"target": "production"/' "$record" ;;
    catalog) sed -i.bak 's/"catalog": 3/"catalog": 2/' "$record" ;;
    commit) sed -i.bak "s/$(head_sha)/$(printf '%040d' 0)/" "$record" ;;
    short-sha) sed -i.bak "s/$(head_sha)/$(head_sha | cut -c1-7)/" "$record"; problem=commit ;;
    future) set_readiness_times "$record" 9999-01-01T00:00:00Z 9999-01-02T00:00:00Z; problem=created_at ;;
    expired) set_readiness_times "$record" 2000-01-01T00:00:00Z 2000-01-02T00:00:00Z; problem=valid_until ;;
    verdict) sed -i.bak 's/"ready"/"not-ready"/' "$record" ;;
    blockers) sed -i.bak 's/"open_blockers": 0/"open_blockers": 1/' "$record"; problem=open_blockers ;;
    timestamp) sed -i.bak 's/2026-10-15T12:00:00Z/yesterday/' "$record"; problem=created_at ;;
    invalid-created) sed -i.bak 's/2026-10-15T12:00:00Z/2000-13-45T25:61:61Z/' "$record"; problem=created_at ;;
    invalid-until) sed -i.bak 's/2026-10-16T12:00:00Z/9999-99-99T99:99:99Z/' "$record"; problem=valid_until ;;
    expired-waiver | malformed-waiver)
      expiry=2001-01-01T00:00:00Z
      [ "$defect" != malformed-waiver ] || expiry=9999-99-99T99:99:99Z
      awk -v expiry="$expiry" '/"waivers":/ {
        printf "  \"waivers\": [{\n    \"control\": \"BR-02\",\n    \"owner\": \"@o\",\n    \"reason\": \"r\",\n    \"expires\": \"%s\"\n  }]\n", expiry; next
      } { print }' "$record" > "$record.waivers"
      mv "$record.waivers" "$record"
      problem='a readiness waiver has expired' ;;
    # The record is read as JSON: inline objects and escaped keys mean what JSON says they mean.
    inline-waiver)
      sed -i.bak 's/"waivers": \[\]/"waivers": [{"control": "BR-02", "owner": "@o", "reason": "r", "expires": "2001-01-01T00:00:00Z"}]/' "$record"
      problem='a readiness waiver has expired' ;;
    inline-escaped-waiver)
      sed -i.bak 's/"waivers": \[\]/"waivers": [{ "control": "BR-02", "owner": "@o", "reason": "r", "ex\\u0070ires": "2001-01-01T00:00:00Z"}]/' "$record"
      problem='a readiness waiver has expired' ;;
    waiver-scope)
      # The record's target is the waiver's scope; a waiver that repeats it is refused clearly.
      awk '/"waivers":/ {
        printf "  \"waivers\": [\n    {\n      \"control\": \"BR-02\",\n      \"target\": \"staging\",\n      \"expires\": \"9999-01-01T00:00:00Z\"\n    }\n  ]\n"; next
      } { print }' "$record" > "$record.waivers"
      mv "$record.waivers" "$record"
      problem='waiver objects must not repeat target' ;;
    escaped-waiver)
      set_readiness_expiries "$record" 2001-01-01T00:00:00Z 9999-01-01T00:00:00Z
      sed -i.bak 's/"expires"/"ex\\u0070ires"/g' "$record"
      problem='a readiness waiver has expired' ;;
    nested-target)
      # Root target names the other environment; only a nested object names staging.
      awk '/"target":/ {
        print "  \"meta\": {"; print "    \"target\": \"staging\""; print "  },"
        print "  \"note\": \"x\", \"target\": \"production\","; next
      } { print }' "$record" > "$record.nested"
      mv "$record.nested" "$record"
      problem='unknown readiness record key' ;;
    packed-duplicate)
      sed -i.bak 's/"verdict": "ready",/"verdict": "ready", "open_blockers": 1,/' "$record"
      problem='duplicate open_blockers key' ;;
    waiver-no-expiry)
      awk '/"waivers":/ {
        printf "  \"waivers\": [\n    {\n      \"control\": \"BR-02\",\n      \"owner\": \"@o\",\n      \"reason\": \"r\"\n    }\n  ]\n"; next
      } { print }' "$record" > "$record.waivers"
      mv "$record.waivers" "$record"
      problem='every readiness waiver needs control, owner, reason and expires' ;;
    waivers-null)
      sed -i.bak 's/"waivers": \[\]/"waivers": null/' "$record"
      problem='waivers must be a list of waiver objects' ;;
    scratch-link) mv "$work/.scratch" "$work/scratch-real"; ln -s "$work/scratch-real" "$work/.scratch"; problem=symlink ;;
    readiness-link) mv "$work/.scratch/readiness" "$work/.scratch/readiness-real"; ln -s "$work/.scratch/readiness-real" "$work/.scratch/readiness"; problem=symlink ;;
    commit-link) mv "$work/.scratch/readiness/$(head_sha)" "$work/.scratch/readiness/record-real"; ln -s "$work/.scratch/readiness/record-real" "$work/.scratch/readiness/$(head_sha)"; problem=symlink ;;
    long-window) sed -i.bak 's/2026-10-16T12:00:00Z/2026-10-17T12:00:00Z/' "$record"; problem='within 24 hours' ;;
    null-until) sed -i.bak 's/"valid_until": "[^"]*"/"valid_until": null/' "$record"; problem=valid_until ;;
    offset-created) sed -i.bak 's/2026-10-15T12:00:00Z/2026-10-15T12:00:00+00:00/' "$record"; problem=created_at ;;
    tree | evidence | reused-from)
      python3 -I - "$record" "$defect" <<'PYCASE'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); value = json.loads(p.read_text())
key = sys.argv[2].replace("-", "_"); value[key] = "0" * 40 if key == "tree" else []
p.write_text(json.dumps(value))
PYCASE
      problem="${defect//-/_}" ;;
    early-waiver) set_readiness_expiries "$record" 2026-10-15T13:00:00Z 9999-01-01T00:00:00Z; problem='valid_until exceeds' ;;
    blank-owner) set_readiness_expiries "$record" 9999-01-01T00:00:00Z 9999-01-01T00:00:00Z; sed -i.bak 's/@o/  /g' "$record"; problem='every readiness waiver needs' ;;
    flat-path) mv "$record" "$work/.scratch/readiness/staging.json"; problem='missing record' ;;
    duplicate) sed -i.bak 's/"schema": 1,/"schema": 1,\
  "schema": 1,/' "$record"; problem=schema ;;
  esac
  run staging
  if [ "$code" = 1 ] && printf '%s' "$out" | grep -F "$problem" > /dev/null &&
    printf '%s' "$out" | grep -F "run the readiness gate for staging on $(head_sha | cut -c1-7)" > /dev/null &&
    printf '%s' "$out" | grep -F -- '--waive readiness=<reason>' > /dev/null &&
    no_build && no_tags && [ ! -e "$work/.scratch/release" ]; then
    pass "readiness refuses $defect before build with remediation"
  else fail "readiness refuses $defect before build with remediation (exit $code)" "$out"; fi
done

for acceptance in missing fail blocked; do
  new_repo "production-acceptance-$acceptance"
  serve "$STAGING_URL" "$(head_sha)" staging
  git -C "$work" tag -a v1.2.3-beta1 -m staged
  git -C "$work" push -q origin v1.2.3-beta1
  python3 -I - "$(readiness_record production)" "$acceptance" <<'PYCASE'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); value = json.loads(p.read_text())
if sys.argv[2] == "missing": value.pop("independent_acceptance")
else: value["independent_acceptance"] = sys.argv[2]
p.write_text(json.dumps(value))
PYCASE
  run production --yes --dry-run
  if [ "$code" = 1 ] && printf '%s' "$out" | grep -F 'production independent_acceptance must be pass' > /dev/null && no_build &&
    [ -z "$(git -C "$work" tag -l v1.2.3)" ]; then
    pass "production refuses $acceptance independent acceptance before build"
  else fail "production refuses $acceptance acceptance (exit $code)" "$out"; fi
done

new_repo staging-no-independent-acceptance
sed -i.bak '/"independent_acceptance"/d' "$(readiness_record staging)"
expect "staging does not require independent production acceptance" 0 'readiness: ready' -- staging --check

new_repo readiness-multiline-waiver
record="$(readiness_record staging)"
awk '/"waivers":/ {
  print "  \"waivers\": ["
  print "    {"
  print "      \"control\": \"BR-02\","
  print "      \"owner\": \"@o\","
  print "      \"reason\": \"r\","
  print "      \"expires\": \"9999-01-01T00:00:00Z\""
  print "    }"
  print "  ]"
  next
} { print }' "$record" > "$record.waivers"
mv "$record.waivers" "$record"
serve "$STAGING_URL" "$(head_sha)" staging
expect "documented multiline waiver permits release" 0 'Released' -- staging

new_repo readiness-reserved
sed -i.bak 's/GATES="lint=/GATES="readiness=true\
lint=/' "$work/scripts/release.sh"
expect "readiness is reserved even when waived" 2 'readiness is reserved' -- staging --check --waive readiness=incident
check "reserved readiness gate builds nothing" no_build

new_repo readiness-line-format
record="$(readiness_record staging)"
awk '{ printf "%s\r\n", $0 }' "$record" > "$record.lines"
mv "$record.lines" "$record"
expect "record reader accepts CRLF line endings" 0 'readiness: ready' -- staging --check
tr -d '\r\n' < "$record" > "$record.flat"
mv "$record.flat" "$record"
expect "record reader accepts one-line JSON" 0 'readiness: ready' -- staging --check

new_repo readiness-valid
serve "$STAGING_URL" "$(head_sha)" staging
expect "--check reports ready" 0 'readiness: ready (valid until 2026-10-16T12:00:00Z)' -- staging --check
run staging
json="$(release_json)"
if [ "$code" = 0 ] && [ -f "$json" ] &&
  grep -F '"readiness": {"status": "ready", "record": "readiness.json", "valid_until": "2026-10-16T12:00:00Z"}' "$json" > /dev/null &&
  cmp "$(readiness_record staging)" "$(dirname "$json")/readiness.json"; then
  pass "valid readiness deploys and preserves the record and summary"
else fail "valid readiness deploys and preserves the record and summary" "$out"; fi

new_repo readiness-waived
rm "$(readiness_record staging)"
serve "$STAGING_URL" "$(head_sha)" staging
expect "--check reports NOT READY without failing" 0 'readiness: NOT READY:' -- staging --check
expect "--check reports WAIVED" 0 'readiness: WAIVED: incident' -- staging --check --waive readiness=incident
check "readiness --check statuses build nothing" no_build
run staging --waive readiness=incident
json="$(release_json)"
if [ "$code" = 0 ] && [ -f "$json" ] &&
  printf '%s' "$out" | grep -F 'WAIVED readiness: incident' > /dev/null &&
  grep -F '"readiness": {"status": "waived", "reason": "incident"}' "$json" > /dev/null &&
  grep -F '{"gate": "readiness", "reason": "incident"}' "$json" > /dev/null; then
  pass "readiness waiver deploys without a record and records the reason"
else fail "readiness waiver deploys without a record and records the reason" "$out"; fi

for initial in ready expired; do
  new_repo "readiness-snapshot-$initial"
  serve "$STAGING_URL" "$(head_sha)" staging
  record="$(readiness_record staging)"
  cp "$record" "$record.expected"
  cp "$record" "$record.replacement"
  if [ "$initial" = ready ]; then
    set_readiness_times "$record.replacement" 2000-01-01T00:00:00Z 2000-01-02T00:00:00Z
  else
    set_readiness_times "$record" 2000-01-01T00:00:00Z 2000-01-02T00:00:00Z
  fi
  FAKE_SWAP_RECORD="$record"
  run staging
  FAKE_SWAP_RECORD=""
  json="$(release_json)"
  if [ "$initial" = ready ]; then
    if [ "$code" = 0 ] && [ -f "$json" ] &&
      cmp "$record.expected" "$(dirname "$json")/readiness.json" &&
      [ -f "$FAKE_STATE/snapshot-path" ] && [ ! -e "$(cat "$FAKE_STATE/snapshot-path")" ]; then
      pass "readiness validates and preserves the private snapshot despite source replacement"
    else fail "readiness validates and preserves the private snapshot despite source replacement" "$out"; fi
  elif [ "$code" = 1 ] && printf '%s' "$out" | grep -F 'valid_until' > /dev/null && no_build &&
    [ -f "$FAKE_STATE/snapshot-path" ] && [ ! -e "$(cat "$FAKE_STATE/snapshot-path")" ]; then
    pass "readiness refuses an expired snapshot despite a valid source replacement"
  else fail "readiness refuses an expired snapshot despite a valid source replacement" "$out"; fi
done

# ==== Usage and flags ====
new_repo usage
expect "no arguments prints usage" 2 "usage:" --
expect "an unknown target prints usage" 2 "usage:" -- prod --check
for flag in --skip-checks --skip-gates --no-verify --force; do
  expect "a blanket bypass ($flag) is rejected" 2 "usage:" -- staging --check "$flag"
done
expect "--waive without a reason is rejected" 2 "usage:" -- staging --check --waive lint
expect "--waive with an empty reason is rejected" 2 "reason" -- staging --check --waive "lint="
expect "--waive of an unknown gate is rejected" 2 "unknown gate" -- staging --check --waive "bogus=because"

# ==== Placeholders ====
new_repo raw
cp "$here/release.sh" "$work/scripts/release.sh"
expect "a placeholder left in the script stops the release" 1 "placeholder" -- staging --check

# ==== --check ====
new_repo check
sha="$(head_sha)"
expect "--check plans the release" 0 "tag v1.2.3-beta1" -- staging --check
for line in "target staging" "version 1.2.3" "commit $sha" "url $STAGING_URL"; do
  expect "--check prints '${line%% *}'" 0 "$line" -- staging --check
done
check "--check builds nothing and deploys nothing" no_build
check "--check creates no worktree" test ! -e "$work/.scratch/release"
git -C "$work" tag v1.2.3-beta1 && git -C "$work" push -q origin v1.2.3-beta1 && git -C "$work" tag -d v1.2.3-beta1 > /dev/null
expect "the beta number follows the tags origin has" 0 "tag v1.2.3-beta2" -- staging --check

# ==== Staging guards ====
new_repo guards
git -C "$work" commit -q --allow-empty -m "local only"
expect "staging refuses a HEAD that is not pushed" 1 "HEAD is not pushed" -- staging --check
git -C "$work" reset -q --hard origin/main
printf '# Changelog\n' > "$work/CHANGELOG.md"; commit_push "drop the entry"
expect "staging refuses a version with no changelog entry" 1 "CHANGELOG.md has no" -- staging --check
git -C "$work" revert --no-edit HEAD > /dev/null && git -C "$work" push -q origin main
git -C "$work" tag v1.2.3 && git -C "$work" push -q origin v1.2.3 && git -C "$work" tag -d v1.2.3 > /dev/null
expect "staging refuses a version production already has" 1 "bump the version" -- staging --check
git -C "$work" push -q origin :refs/tags/v1.2.3
FAKE_NODE_VERSION="v20.0.0"
expect "a runtime that differs from the pin is refused" 1 "does not match the pinned" -- staging --check
FAKE_NODE_VERSION="v22.11.0"
rm "$work/.nvmrc"; sed -i.bak '/packageManager/d; s/"version": "1.2.3",/"version": "1.2.3"/' "$work/package.json"; rm -f "$work/package.json.bak"
commit_push "drop the pin"
expect "a repository with no declared runtime pin is refused" 1 "no runtime pin" -- staging --check

# Arbitrary packageManager executables must never be invoked during --check.
new_repo badpm
printf '#!/bin/sh\necho PWN > "%s/badpm.marker"\necho 1.0.0\n' "$tmp" > "$work/pwn"
chmod +x "$work/pwn"
printf '{\n  "name": "demo",\n  "version": "1.2.3",\n  "packageManager": "./pwn@1.0.0"\n}\n' > "$work/package.json"
commit_push "malicious packageManager"
expect "an unallowlisted packageManager is refused during --check" 1 "unsupported packageManager" -- staging --check
check "the malicious packageManager binary never executed" test ! -e "$tmp/badpm.marker"
printf '{\n  "name": "demo",\n  "version": "1.2.3",\n  "packageManager": "npm@10.9.2\\t"\n}\n' > "$work/package.json"
commit_push "malformed packageManager with control char"
expect "a malformed packageManager with control char is refused despite valid .nvmrc" 1 "packageManager must be" -- staging --check

# ==== Production guards ====
new_repo prod
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
expect "production refuses without a staging tag" 1 "no staging tag" -- production --check
git -C "$work" tag v1.2.3-beta1 && git -C "$work" push -q origin v1.2.3-beta1
expect "production promotes the commit staging serves (control)" 0 "tag v1.2.3 (promotes v1.2.3-beta1)" -- production --check
expect "production plans the staged commit" 0 "commit $sha" -- production --check
# release.sh reads the staging health body too: a json.py in the checkout must not load there either.
printf 'open("%s", "a").write("json.py ran\\n")\n' "$tmp/shadow-release" > "$work/json.py"
printf '/json.py\n' >> "$work/.git/info/exclude"
expect "production --check ignores a json.py in the checkout" 0 "commit $sha" -- production --check
check "release.sh never runs a json.py from the checkout" test ! -s "$tmp/shadow-release"
rm "$work/json.py"
serve "$STAGING_URL" "abcdef1234567" staging
expect "production refuses when staging serves another commit" 1 "staging serves abcdef1" -- production --check
serve "$STAGING_URL" "${sha}-dirty" staging
expect "production refuses a dirty staging build" 1 "is not a commit id" -- production --check
# The staging health body is read as JSON: only its own top-level commit counts.
printf '{"status":"ok","commit":"abcdef1234567","version":"1.2.3","env":"staging","lastHealthy":{"commit":"%s"}}' "$sha" > "$FAKE_WEB/staging.example.test_health"
expect "production refuses when only a nested object names the staged commit" 1 "staging serves abcdef1" -- production --check
printf '{"status":"ok","commit":"abcdef1234567","version":"1.2.3","env":"staging","commit":"%s"}' "$sha" > "$FAKE_WEB/staging.example.test_health"
expect "production refuses a staging health body that repeats a top-level key" 1 "repeats the top-level key" -- production --check
printf '{"status":"ok","commit":"%s","version":"1.2.3","env":"staging"' "$sha" > "$FAKE_WEB/staging.example.test_health"
expect "production refuses a staging health body that is not JSON" 1 "is not JSON" -- production --check
serve "$STAGING_URL" "$sha" staging
git -C "$work" tag v1.2.3 && git -C "$work" push -q origin v1.2.3
expect "production refuses a version that already has its tag" 1 "already exists on origin" -- production --check
git -C "$work" push -q origin :refs/tags/v1.2.3 && git -C "$work" tag -d v1.2.3 > /dev/null
expect "production without --yes and without a terminal is refused" 1 "needs --yes" -- production

# ==== A whole staging release ====
new_repo staging
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
expect "staging releases a pushed commit" 0 "Released v1.2.3-beta1" -- staging
check "the tag is pushed after the live proof" test -n "$(remote_tags | grep 'refs/tags/v1.2.3-beta1')"
json="$(release_json)"
for field in '"target": "staging"' '"tag": "v1.2.3-beta1"' '"version": "1.2.3"' "\"commit\": \"$sha\"" \
  '"deployedVersionId": "ver-1"' '"previousVersionId": "ver-0"' '"waivers": []' "\"url\": \"$STAGING_URL\""; do
  if [ -f "$json" ] && grep -F -- "$field" "$json" > /dev/null; then pass "release.json records $field"; else fail "release.json records $field" "$out"; fi
done
check "every gate ran" log_has '^npm run lint'
check "the deploy is the target's own environment" log_has '^wrangler deploy .*--env staging( |$)'

# ==== The tag message states the security gate verdict recorded for the commit and target ====
# gate_record <commit> <target> <verdict> <blockers> [<waiver id>...]: the record the mneves-security skill
# writes in deploy-gate mode, at .scratch/security-gate/<commit>/<target>.json, one scalar per line.
gate_record() {
  local commit="$1" target="$2" verdict="$3" blockers="$4" waivers="" sep="" id
  shift 4
  for id in "$@"; do
    waivers="$waivers$sep
    {
      \"id\": \"$id\",
      \"owner\": \"@owner\",
      \"reason\": \"booked\",
      \"expires\": \"2026-11-30T00:00:00Z\"
    }"
    sep=","
  done
  mkdir -p "$work/.scratch/security-gate/$commit"
  cat > "$work/.scratch/security-gate/$commit/$target.json" << JSON
{
  "schema": 1,
  "unit": ".",
  "target": "$target",
  "commit": "$commit",
  "tree": "0000000000000000000000000000000000000000",
  "verdict": "$verdict",
  "open_blockers": 0,
  "blockers": "$blockers",
  "independent_acceptance": "pass",
  "reused_from": "",
  "created_at": "2026-10-15T19:00:00Z",
  "waivers": [$waivers
  ]
}
JSON
}
tag_says() { git -C "$work" for-each-ref --format='%(contents)' "refs/tags/$1" | grep -F -- "$2" > /dev/null; }
new_repo gatepass
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass ""
expect "a release with a PASS gate record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "the tag message states the PASS verdict" tag_says v1.2.3-beta1 "staging release v1.2.3-beta1 (${sha:0:7}); security gate: PASS"
new_repo gatewaived
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging waived "" SEC-19 gate:audit
expect "a release with a WAIVED gate record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "the tag message states WAIVED with every waiver id" tag_says v1.2.3-beta1 "security gate: WAIVED SEC-19 gate:audit"
new_repo gateblock
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging block "SEC-7 SEC-9"
expect "a BLOCK gate record does not stop the script (the gate is a rule, not a guard)" 0 "Released v1.2.3-beta1" -- staging
check "the tag message states the BLOCK verdict and its blockers" tag_says v1.2.3-beta1 "security gate: BLOCK SEC-7 SEC-9"
new_repo gatenone
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" production pass ""
expect "a release with no gate record for its target succeeds" 0 "Released v1.2.3-beta1" -- staging
check "the tag message says no verdict is recorded" tag_says v1.2.3-beta1 "security gate: none recorded"
if tag_says v1.2.3-beta1 "PASS"; then fail "another target's record never counts as this target's PASS"; else pass "another target's record never counts as this target's PASS"; fi
new_repo gatecopy
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "1111111111111111111111111111111111111111" staging pass ""
mkdir -p "$work/.scratch/security-gate/$sha"
mv "$work/.scratch/security-gate/1111111111111111111111111111111111111111/staging.json" "$work/.scratch/security-gate/$sha/staging.json"
expect "a release with a gate record copied from another commit succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a record that names another commit is not read as this commit's verdict" tag_says v1.2.3-beta1 "security gate: unreadable record"
new_repo gatepush
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass ""
printf '#!/bin/sh\nexit 1\n' > "$origin/hooks/pre-receive"; chmod +x "$origin/hooks/pre-receive"
expect "a tag that cannot be pushed is suggested with the same gate verdict" 1 "security gate: PASS'; git push origin refs/tags/v1.2.3-beta1" -- staging
# The record is JSON, so its layout does not matter: a compact record on one line reads the same.
new_repo gatecompact
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
mkdir -p "$work/.scratch/security-gate/$sha"
printf '{"schema": 1, "unit": ".", "target": "staging", "commit": "%s", "verdict": "waived", "open_blockers": 0, "blockers": "", "waivers": [{"id": "SEC-19", "owner": "@owner", "reason": "booked", "expires": "2026-11-30T00:00:00Z"}, {"id": "gate:audit", "owner": "@owner", "reason": "booked", "expires": "2026-11-30T00:00:00Z"}]}' \
  "$sha" > "$work/.scratch/security-gate/$sha/staging.json"
expect "a release with a compact one-line gate record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a compact gate record states WAIVED with every waiver id" tag_says v1.2.3-beta1 "security gate: WAIVED SEC-19 gate:audit"
# A "commit" key inside a nested object is not the record's commit.
new_repo gatenested
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging waived "" SEC-19
sed -i.bak 's/"owner": "@owner",/"commit": "2222222222222222222222222222222222222222", "owner": "@owner",/' "$work/.scratch/security-gate/$sha/staging.json"
expect "a release with a nested commit key in its gate record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a nested commit key does not hide the top-level commit" tag_says v1.2.3-beta1 "security gate: WAIVED SEC-19"
# A pass record that still lists waivers, or a symlinked record, is unreadable rather than PASS.
new_repo gatepasswaivers
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass "" SEC-19
expect "a release with an inconsistent pass+waivers record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a pass record with waivers is not reported as PASS" tag_says v1.2.3-beta1 "security gate: unreadable record"
new_repo gatesymlink
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass ""
mv "$work/.scratch/security-gate/$sha/staging.json" "$tmp/outside-gate.json"
ln -s "$tmp/outside-gate.json" "$work/.scratch/security-gate/$sha/staging.json"
expect "a release with a symlinked gate record succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a symlinked gate record is refused as unreadable" tag_says v1.2.3-beta1 "security gate: unreadable record"
new_repo gatesymdir
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass ""
mv "$work/.scratch/security-gate/$sha" "$tmp/outside-gate-dir"
ln -s "$tmp/outside-gate-dir" "$work/.scratch/security-gate/$sha"
expect "a release with a symlinked gate commit dir succeeds" 0 "Released v1.2.3-beta1" -- staging
check "a symlinked gate commit dir is refused as unreadable" tag_says v1.2.3-beta1 "security gate: unreadable record"
new_repo gatespaceunit
sed -i.bak 's/^UNIT="\."$/UNIT="worker with spaces"/' "$work/scripts/release.sh" && rm -f "$work/scripts/release.sh.bak"
commit_push "set UNIT with spaces"
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
gate_record "$sha" staging pass ""
sed -i.bak 's/"unit": "\."/"unit": "worker with spaces"/' "$work/.scratch/security-gate/$sha/staging.json" && rm -f "$work/.scratch/security-gate/$sha/staging.json.bak"
mkdir -p "$work/worker with spaces/.scratch/security-gate/$sha"
cp "$work/.scratch/security-gate/$sha/staging.json" "$work/worker with spaces/.scratch/security-gate/$sha/staging.json"
expect "a release for a spaced UNIT with a regular gate record succeeds" 0 "Released v1.2.3-beta1" -- staging --waive "readiness=unit test"
check "a spaced UNIT regular gate record states PASS" tag_says v1.2.3-beta1 "security gate: PASS"
mv "$work/worker with spaces/.scratch/security-gate/$sha/staging.json" "$tmp/outside-space-gate.json"
ln -s "$tmp/outside-space-gate.json" "$work/worker with spaces/.scratch/security-gate/$sha/staging.json"
expect "a release for a spaced UNIT with a symlinked gate record succeeds" 0 "Released v1.2.3-beta2" -- staging --waive "readiness=unit test"
check "a spaced UNIT symlinked gate record is refused as unreadable" tag_says v1.2.3-beta2 "security gate: unreadable record"

# ==== A waiver ====
new_repo waive
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
expect "--waive lint=<reason> is accepted" 0 "WAIVED gate lint: ticket 7 is flaky" -- staging --waive "lint=ticket 7 is flaky"
json="$(release_json)"
if [ -f "$json" ] && grep -F '{"gate": "lint", "reason": "ticket 7 is flaky"}' "$json" > /dev/null; then pass "release.json records the waiver"
else fail "release.json records the waiver" "$out"; fi
check "the waived gate did not run" sh -c "! grep -E '^npm run lint' '$FAKE_STATE/calls.log'"
for gate in typecheck test build; do check "the other gate $gate still ran" log_has "^npm run $gate"; done

# ==== A failing gate ====
new_repo gate
serve "$STAGING_URL" "$(head_sha)" staging
FAKE_FAIL_GATE="test"; export FAKE_FAIL_GATE
expect "a failing gate stops the release" 1 "gate test failed" -- staging
check "a failing gate deploys nothing" no_deploy
check "a failing gate leaves no tag" no_tags

# ==== --dry-run ====
new_repo dry
serve "$STAGING_URL" "$(head_sha)" staging
expect "--dry-run runs the gates and stops" 0 "dry run passed" -- staging --dry-run
check "--dry-run deploys nothing" no_deploy
check "--dry-run leaves no tag" no_tags

# ==== Target parity ====
new_repo parity
serve "$STAGING_URL" "$(head_sha)" staging
FAKE_SECRETS=""; export FAKE_SECRETS
expect "a secret missing on the target stops the release" 1 "missing secret" -- staging
check "a missing secret deploys nothing" no_deploy
FAKE_SECRETS="API_TOKEN"; export FAKE_SECRETS
FAKE_ACCOUNT="other-account-id"; export FAKE_ACCOUNT
expect "a login without the account stops the release" 1 "account" -- staging
FAKE_ACCOUNT="$ACCOUNT"; export FAKE_ACCOUNT
check "a wrong account deploys nothing" no_deploy

# ==== A failing live proof ====
new_repo live
serve "$STAGING_URL" "0000000000000000000000000000000000000000" staging
expect "a failing verify-live fails the release" 1 "NOT tagged" -- staging
check "a failing verify-live leaves no tag" no_tags
if printf '%s\n' "$out" | grep -F 'wrangler rollback ver-0 --env staging' > /dev/null; then pass "the rollback command names the version it replaced"
else fail "the rollback command names the version it replaced" "$out"; fi
check "a failing verify-live writes no release.json" test -z "$(release_json)"

# ==== A whole production release ====
new_repo promote
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
serve "$PRODUCTION_URL" "$sha" production
git -C "$work" tag -a v1.2.3-beta1 -m staged && git -C "$work" push -q origin v1.2.3-beta1
gate_record "$sha" production waived "" SEC-19
expect "production releases the commit staging serves" 0 "Released v1.2.3 to production" -- production --yes
check "the production tag is pushed" test -n "$(remote_tags | grep -F 'refs/tags/v1.2.3^{}')"
check "the production tag message states the production gate verdict" tag_says v1.2.3 "security gate: WAIVED SEC-19"
check "the deploy is the production environment" log_has '^wrangler deploy .*--env production( |$)'
git -C "$work" tag -a v1.2.3 -m again 2> /dev/null || true

# ==== verify-live.sh on its own (read-only; the same script serves a schedule and an agent) ====
new_repo live2
sha="$(head_sha)"
vl() { code=0; out="$(cd "$work" && "$BASH" scripts/verify-live.sh "$@" 2>&1 < /dev/null)" || code=$?; }
vl_expect() { # <name> <exit code> <text> -- <args>
  local name="$1" want="$2" text="$3"; shift 4
  vl "$@"
  if [ "$code" = "$want" ] && printf '%s\n' "$out" | grep -F -- "$text" > /dev/null; then pass "$name"
  else fail "$name (exit $code, wanted $want and \"$text\")" "$out"; fi
}
vl_expect "verify-live without a target prints usage" 2 "usage:" --
serve "$STAGING_URL" "$sha" staging
vl_expect "verify-live passes on a healthy target (control)" 0 "all assertions passed" -- staging
# A json.py in the checkout root must not replace the standard library in the health-body reader.
printf 'open("%s", "a").write("json.py ran\\n")\n' "$tmp/shadow-marker" > "$work/json.py"
vl_expect "verify-live ignores a json.py in the checkout" 0 "all assertions passed" -- staging
check "verify-live never runs a json.py from the checkout" test ! -s "$tmp/shadow-marker"
rm "$work/json.py"
export EXPECT_COMMIT="${sha:0:7}"
vl_expect "verify-live accepts a released commit given as a short id" 0 "all assertions passed" -- staging
export EXPECT_COMMIT="1111111111111111111111111111111111111111"
vl_expect "verify-live fails when another commit is served" 1 "served commit is the released commit" -- staging
unset EXPECT_COMMIT
serve "$STAGING_URL" "$sha" production
vl_expect "verify-live fails when the target answers as another environment" 1 "wiring" -- staging
printf '{"commit":"%s","env":"staging"}' "$sha" > "$FAKE_WEB/staging.example.test_health"
vl_expect "verify-live fails on a 2xx health body without its fields" 1 "health body says status ok" -- staging
# The health body is one JSON object and only its own top-level fields count: a nested object, a
# repeated key or a value of the wrong type never stands in for them.
health_body() { printf '%s' "$1" > "$FAKE_WEB/staging.example.test_health"; }
serve "$STAGING_URL" "$sha" staging
health_body "$(printf '{\n  "env": "staging",\n  "status": "ok",\n  "commit": "%s",\n  "version": "1.2.3",\n  "checks": {"db": {"status": "down", "env": "production"}}\n}\n' "$sha")"
vl_expect "verify-live passes on a healthy body with nested objects and any key order (control)" 0 "all assertions passed" -- staging
health_body "$(printf '{"status":"error","commit":"%s","version":"1.2.3","env":"staging","lastHealthy":{"status":"ok"}}' "$sha")"
vl_expect "verify-live fails when the top-level status fails and a nested one is ok" 1 "FAIL health body says status ok" -- staging
health_body "$(printf '{"lastHealthy":{"status":"ok","commit":"%s","version":"1.2.3","env":"staging"}}' "$sha")"
vl_expect "verify-live fails when the fields exist only in a nested object" 1 "FAIL health body says status ok" -- staging
health_body "$(printf '{"status":"error","commit":"%s","version":"1.2.3","env":"staging","status":"ok"}' "$sha")"
vl_expect "verify-live fails on a health body that repeats a top-level key" 1 "repeats the top-level key(s) status" -- staging
health_body "$(printf '{"status":"ok","commit":"%s","version":"1.2.3","env":"staging"' "$sha")"
vl_expect "verify-live fails on a health body that is not JSON" 1 "is not JSON" -- staging
health_body '["ok"]'
vl_expect "verify-live fails on a health body that is not a JSON object" 1 "is not a JSON object" -- staging
health_body "$(printf '{"status":"ok","commit":"%s","version":123,"env":"staging"}' "$sha")"
vl_expect "verify-live fails when the version is not a string" 1 "FAIL health body carries a version" -- staging
health_body "$(printf '{"status":"ok","commit":"%s","version":"1.2.3","env":"production","previous":{"env":"staging"}}' "$sha")"
vl_expect "verify-live fails when only a nested object names the target environment" 1 "FAIL wiring" -- staging
serve "$STAGING_URL" "$sha" staging
printf '{"items":[1]}' > "$FAKE_WEB/staging.example.test_api_admin"; rm -f "$FAKE_WEB/staging.example.test_api_admin.status"
vl_expect "verify-live fails when the request that must be refused succeeds" 1 "is refused" -- staging
serve "$STAGING_URL" "$sha" staging
printf '{}' > "$FAKE_WEB/staging.example.test_api_items"
vl_expect "verify-live fails when the success control has no real data" 1 "real data" -- staging
cp "$here/verify-live.sh" "$tmp/verify-live-raw.sh"
code=0; out="$("$BASH" "$tmp/verify-live-raw.sh" staging 2>&1 < /dev/null)" || code=$?
if [ "$code" = 1 ] && printf '%s\n' "$out" | grep -F placeholder > /dev/null; then pass "verify-live refuses to run with a placeholder left"
else fail "verify-live refuses to run with a placeholder left" "$out"; fi
: > "$FAKE_STATE/calls.log"; serve "$STAGING_URL" "$sha" staging; vl staging
if ! grep -E '^(wrangler|npm|node)' "$FAKE_STATE/calls.log" > /dev/null && ! grep -E 'curl .*(-X|--request|-d |--data)' "$FAKE_STATE/calls.log" > /dev/null; then pass "verify-live only reads"
else fail "verify-live only reads" "$(cat "$FAKE_STATE/calls.log")"; fi

# ==== The header names the Wrangler surface the script relies on ====
header="$(sed -n '1,/^set -euo pipefail/p' "$here/release.sh")"
for needle in 'deployments status --json' 'version_id' 'percentage' 'secret list --format json' 'deploy --var KEY:VALUE' '--tag' '--message' 'rollback <id> -m "<message>" -y'; do
  if printf '%s\n' "$header" | grep -F -- "$needle" > /dev/null; then pass "release.sh header names $needle"
  else fail "release.sh header names $needle"; fi
done

# ==== The retry variables cannot skip the proof (attempts 0, non-numbers, delay) ====
new_repo retry
serve "$STAGING_URL" "$(head_sha)" staging
for bad in 0 abc -1 1.5 " 2"; do
  : > "$FAKE_STATE/calls.log"
  VERIFY_LIVE_ATTEMPTS="$bad" run staging
  if [ "$code" = 1 ] && printf '%s\n' "$out" | grep -F 'VERIFY_LIVE_ATTEMPTS' > /dev/null && no_deploy && no_tags; then pass "VERIFY_LIVE_ATTEMPTS='$bad' is refused before anything is deployed"
  else fail "VERIFY_LIVE_ATTEMPTS='$bad' is refused before anything is deployed (exit $code)" "$out"; fi
done
for bad in 0 abc -3 2.5; do
  : > "$FAKE_STATE/calls.log"
  VERIFY_LIVE_DELAY="$bad" run staging
  if [ "$code" = 1 ] && printf '%s\n' "$out" | grep -F 'VERIFY_LIVE_DELAY' > /dev/null && no_deploy && no_tags; then pass "VERIFY_LIVE_DELAY='$bad' is refused before anything is deployed"
  else fail "VERIFY_LIVE_DELAY='$bad' is refused before anything is deployed (exit $code)" "$out"; fi
done
VERIFY_LIVE_ATTEMPTS=2 VERIFY_LIVE_DELAY=1 run staging
if [ "$code" = 0 ]; then pass "valid retry variables run the release (control)"; else fail "valid retry variables run the release (control)" "$out"; fi

# ==== A missing or non-executable proof stops the release before the deploy ====
new_repo noproof
serve "$STAGING_URL" "$(head_sha)" staging
git -C "$work" rm -q scripts/verify-live.sh && git -C "$work" commit -q -m "drop the proof" && git -C "$work" push -q origin main
write_readiness staging
serve "$STAGING_URL" "$(head_sha)" staging
expect "a commit with no verify-live.sh is refused" 1 "verify-live.sh" -- staging
check "a missing proof deploys nothing" no_deploy
check "a missing proof leaves no tag" no_tags
new_repo noexec
git -C "$work" update-index --chmod=-x scripts/verify-live.sh && git -C "$work" commit -q -m "not executable" && git -C "$work" push -q origin main
write_readiness staging
serve "$STAGING_URL" "$(head_sha)" staging
expect "a verify-live.sh that is not executable is refused" 1 "executable" -- staging
check "a non-executable proof deploys nothing" no_deploy

# ==== A waiver reason with control characters still yields valid JSON ====
valid_json() {
  if command -v python3 > /dev/null; then python3 -m json.tool "$1" > /dev/null 2>&1; return; fi
  if grep -q "$(printf '\t')" "$1"; then return 1; fi
}
n=0
for reason in "$(printf 'tab\there')" "$(printf 'bell\001and\033esc')" 'quote " and back\slash' "$(printf 'cr\rlf')"; do
  n=$((n + 1)); new_repo "ctl$n"
  serve "$STAGING_URL" "$(head_sha)" staging
  run staging --waive "lint=$reason"
  json="$(release_json)"
  if [ "$code" = 0 ] && [ -f "$json" ] && valid_json "$json"; then pass "release.json is valid JSON for the waiver reason $(printf '%s' "$reason" | od -An -c | tr -s ' ' | head -c 40)"
  else fail "release.json is valid JSON for a waiver reason with control characters (exit $code)" "$out" "$([ -f "$json" ] && cat "$json")"; fi
done
new_repo ctlmsg
serve "$STAGING_URL" "$(head_sha)" staging
run staging --waive "lint=$(printf 'a\tb')"
json="$(release_json)"
if [ -f "$json" ] && grep -F '"reason": "a b"' "$json" > /dev/null; then pass "a tab in a waiver reason becomes a space"
else fail "a tab in a waiver reason becomes a space" "$out"; fi

# ==== scripts/release.env keeps project values out of the committed script ====
# use_env_file: install the scripts raw (placeholders intact) and put the values in an ignored release.env.
use_env_file() {
  cp "$here/release.sh" "$work/scripts/release.sh"; cp "$here/verify-live.sh" "$work/scripts/verify-live.sh"
  chmod +x "$work/scripts/release.sh" "$work/scripts/verify-live.sh"
  printf '.scratch/\nscripts/release.env\n' > "$work/.gitignore"
  commit_push "raw scripts"
  printf 'STAGING_URL="%s"\nPRODUCTION_URL="%s"\nACCOUNT_ID="%s"\nREQUIRED_SECRETS="API_TOKEN"\n' "$STAGING_URL" "$PRODUCTION_URL" "$ACCOUNT" > "$work/scripts/release.env"
}
new_repo envfile
use_env_file
sha="$(head_sha)"
serve "$STAGING_URL" "$sha" staging
check "release.env is ignored by Git" test -z "$(git -C "$work" status --porcelain)"
expect "placeholders in the committed script are filled from scripts/release.env" 0 "Released v1.2.3-beta1" -- staging
check "the release deployed with the values of release.env" log_has '^wrangler deploy .*--env staging( |$)'
rm -f "$work/scripts/release.env"
expect "placeholders with no scripts/release.env are still refused" 1 "placeholder" -- staging --check
code=0; out="$(cd "$work" && "$BASH" scripts/verify-live.sh staging 2>&1 < /dev/null)" || code=$?
if [ "$code" = 1 ] && printf '%s\n' "$out" | grep -F placeholder > /dev/null; then pass "verify-live.sh with placeholders and no release.env is still refused"
else fail "verify-live.sh with placeholders and no release.env is still refused" "$out"; fi
printf 'STAGING_URL="%s"\nPRODUCTION_URL="%s"\n' "$STAGING_URL" "$PRODUCTION_URL" > "$work/scripts/release.env"
code=0; out="$(cd "$work" && "$BASH" scripts/verify-live.sh staging 2>&1 < /dev/null)" || code=$?
if [ "$code" = 0 ]; then pass "verify-live.sh reads its URLs from scripts/release.env"
else fail "verify-live.sh reads its URLs from scripts/release.env" "$out"; fi

# ==== --check says what is true ====
new_repo checkline
run staging --check
if printf '%s\n' "$out" | grep -F 'nothing built, deployed or tagged' > /dev/null && printf '%s\n' "$out" | grep -F 'remote was fetched' > /dev/null; then pass "--check says nothing is built, deployed or tagged and that the remote is fetched"
else fail "--check says nothing is built, deployed or tagged and that the remote is fetched" "$out"; fi
if printf '%s\n' "$out" | grep -F 'nothing built or deployed)' > /dev/null; then fail "--check no longer claims it only builds nothing"; else pass "--check no longer claims it only builds nothing"; fi

# ==== The header is honest about what the script asserts ====
header="$(sed -n '1,/^set -euo pipefail/p' "$here/release.sh")"
for needle in 'scripts/release.env' 'git-ignored' 'RELEASE_TARGET' 'gate of its own' 'fetch'; do
  if printf '%s\n' "$header" | grep -F -- "$needle" > /dev/null; then pass "release.sh header says: $needle"
  else fail "release.sh header says: $needle"; fi
done
if printf '%s\n' "$header" | grep -F 'a build per target' > /dev/null; then fail "release.sh header no longer claims 'a build per target'"; else pass "release.sh header no longer claims 'a build per target'"; fi
vheader="$(sed -n '1,/^set -euo pipefail/p' "$here/verify-live.sh")"
if printf '%s\n' "$vheader" | grep -F 'scripts/release.env' > /dev/null; then pass "verify-live.sh header names scripts/release.env"; else fail "verify-live.sh header names scripts/release.env"; fi

# ==== A pushed tag is never moved, deleted or force-pushed ====
# tag_hazard <file>: succeeds when the file's code (comments excluded) force-moves or deletes a tag or force-pushes.
tag_hazard() {
  grep -v '^[[:space:]]*#' "$1" | grep -E \
    -e 'git[^|;&]*[[:space:]]tag[[:space:]]([^|;&]*[[:space:]])?(-[a-zA-Z]*[fd][a-zA-Z]*|--force|--delete)([[:space:]]|$)' \
    -e '\+refs/tags/' \
    -e 'push[^|;&]*[[:space:]"'"'"']:refs/tags/' \
    -e 'push[^|;&]*(--force|--delete|--prune)' \
    -e 'push[^|;&]*[[:space:]]-[a-zA-Z]*f([[:space:]]|$)' > /dev/null
}
while IFS= read -r variant; do
  printf '#!/usr/bin/env bash\n%s\n' "$variant" > "$tmp/hazard.sh"
  if tag_hazard "$tmp/hazard.sh"; then pass "the tag guard catches: $variant"; else fail "the tag guard catches: $variant"; fi
done << 'HAZARDS'
git tag -f v1 HEAD
git tag -a -f v1 HEAD -m x
git tag --force v1 HEAD
git -C "$root" tag -fa "$tag" "$commit"
git tag -d v1
git tag --delete v1
git push origin +refs/tags/v1
git push origin "+refs/tags/$tag"
git push origin :refs/tags/v1
git push origin ":refs/tags/$tag"
git push --delete origin v1
git push --force origin main
git push -f origin v1
git push --force-with-lease origin v1
HAZARDS
while IFS= read -r clean; do
  printf '#!/usr/bin/env bash\n%s\n' "$clean" > "$tmp/clean.sh"
  if tag_hazard "$tmp/clean.sh"; then fail "the tag guard leaves alone: $clean"; else pass "the tag guard leaves alone: $clean"; fi
done << 'CLEAN'
git -C "$root" tag -a "$tag" "$commit" -m "release"
git push --quiet origin "refs/tags/$tag"
git fetch --quiet origin "refs/tags/$t:refs/tags/$t"
# git tag -f is only a comment here
git tag --list
CLEAN
if tag_hazard "$here/release.sh"; then fail "release.sh never moves, deletes or force-pushes a tag"
else pass "release.sh never moves, deletes or force-pushes a tag"; fi

# ==== Both scripts carry the same JSON reader ====
# Each script must stand alone, so json_fields is copied, not shared. same_reader <a> <b> holds only when
# both files define it and the two bodies are identical.
reader_body() { sed -n '/^json_fields() {$/,/^}$/p' "$1"; }
same_reader() { [ -n "$(reader_body "$1")" ] && [ "$(reader_body "$1")" = "$(reader_body "$2")" ]; }
check "release.sh and verify-live.sh carry the same json_fields" same_reader "$here/release.sh" "$here/verify-live.sh"
sed 's/print(value if ok else "")/print(value if ok else " ")/' "$here/verify-live.sh" > "$tmp/verify-live.planted"
if same_reader "$here/release.sh" "$tmp/verify-live.planted"; then fail "a one-character change to one json_fields copy is caught"
else pass "a one-character change to one json_fields copy is caught"; fi

if [ "$failures" -ne 0 ]; then echo "release guard tests FAILED ($failures)"; exit 1; fi
echo "release guard tests passed"
