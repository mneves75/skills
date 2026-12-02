#!/usr/bin/env bash
# Reference scripts/release.sh for ONE Cloudflare Worker with two Wrangler environments
# (`staging` and `production`) and no database. It follows references/release-contract.md.
# release-contract: 2
#
#   scripts/release.sh <staging|production> [--check] [--dry-run] [--waive <gate>=<reason>]... [--yes]
#
#   staging     the tip of the remote default branch; tag vX.Y.Z-betaN after verify-live passes
#   production  the commit of the newest staging tag, only while staging serves it; tag vX.Y.Z
#   --check     print the plan (target, version, commit, tag, URL), check the runtime pin, exit; nothing is
#               built, deployed or tagged, but the remote IS fetched (the ancestry checks need it, and it
#               writes .git/FETCH_HEAD) and a production plan reads the live staging page
#   --dry-run   everything up to the deploy; nothing is published and no tag is made
#   --waive     skip ONE named gate for a stated reason; recorded in release.json (repeatable)
#   --yes       skip the production confirmation prompt (the owner already approved the candidate)
# There is no flag that skips every gate: an unknown argument prints the usage and exits 2.
#
# Install: copy this file and verify-live.sh to scripts/, make both executable, replace every
# __PLACEHOLDER__ below, edit the gate list, and give the Worker a /health handler that answers
# {"status":"ok","commit":"<APP_COMMIT>","version":"<APP_VERSION>","env":"<APP_ENV>"} from the vars
# this script passes to `wrangler deploy --var`. The script refuses to run while a placeholder remains.
# The repository must ignore `.scratch/` (evidence and the build checkout live there).
# A public repository can keep the four project values (STAGING_URL, PRODUCTION_URL, ACCOUNT_ID,
# REQUIRED_SECRETS) out of the committed file: put the same assignments in scripts/release.env, which
# both scripts source before the placeholder check. That file is shell code and MUST be git-ignored.
#
# Guarantees covered here: 1 pushed source, 2 promotion, 3 runtime pin, 4 gates and waivers,
# 6 target parity (partly, see below), 7 live proof with a rollback command, 8 tag after proof,
# 9 release.json, 10 --check, 11 readiness record for the exact candidate.
# Each tag message states the security gate verdict that the mneves-security skill recorded for the
# commit and target in .scratch/security-gate/<commit>/<target>.json (PASS, WAIVED with the waived ids,
# BLOCK with its blockers), or "none recorded"; the script never refuses a release over it.
# Guarantee 6 here means two things only: the required secrets are checked on the target, and every
# gate and the build run with RELEASE_TARGET and RELEASE_COMMIT set. Nothing in this script asserts a
# build-time value. A project that bakes target-specific values into its build (keys, endpoints) must
# assert them in a gate of its own, for example a check of the built output against the target.
# Guarantee 5 (recovery point) does not apply to a Worker without a database. A project with
# migrations MUST add it before the deploy step: export the database, capture a recovery point
# (D1 Time Travel bookmark), refuse destructive SQL unless its own flag is passed, then migrate.
#
# Wrangler surface it relies on (check each against your pinned Wrangler before the first real run):
# `whoami` printing the account id; `deployments status --json` printing a `versions` array whose items carry `version_id` and
# `percentage`; `secret list --format json` printing items with a `name`; `deploy --var KEY:VALUE`
# (repeatable) with `--tag` and `--message`; and `rollback <id> -m "<message>" -y`; each with `--env <target>`.
#
# Needs bash 3.2+ (macOS default), git, curl, sed, awk, tr and python3 (standard library only; it parses
# the staging health body), plus wrangler and the package manager the repository pins. The release
# runs `npm ci` and the gates in a fresh checkout of the commit; change that line and the gate
# commands for pnpm, bun or yarn.
set -euo pipefail

usage="usage: scripts/release.sh <staging|production> [--check] [--dry-run] [--waive <gate>=<reason>]... [--yes]"

# ---- ADAPT: values this project owns ----
STAGING_URL="__STAGING_URL__"
PRODUCTION_URL="__PRODUCTION_URL__"
ACCOUNT_ID="__ACCOUNT_ID__"
# Deployable unit path relative to the repository root.
UNIT="."
# Secrets that must exist on each target, space separated; the word none states there are none.
REQUIRED_SECRETS="__REQUIRED_SECRETS__"
# A public repository can keep the four values above out of the committed script: put the same
# assignments in scripts/release.env (git-ignored, sourced here before the placeholder check).
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
[ ! -f "$script_dir/release.env" ] || . "$script_dir/release.env"
# One gate per line: <name>=<command>. Each runs in the fresh checkout; --waive names one of these.
GATES="lint=npm run lint
typecheck=npm run typecheck
test=npm run test
build=npm run build"

die() { echo "release: $*" >&2; exit 1; }
say() { printf '\n==> %s\n' "$*"; }
bad_usage() { echo "release: $*" >&2; echo "$usage" >&2; exit 2; }

gate_names() { printf '%s\n' "$GATES" | sed -n 's/^\([^=]*\)=.*/\1/p'; }
if gate_names | grep -qx readiness; then bad_usage "readiness is reserved and cannot appear in GATES"; fi

# ---- Arguments ----
target="${1:-}"
case "$target" in staging | production) shift ;; *) echo "$usage" >&2; exit 2 ;; esac
check=0 dry=0 yes=0 waivers=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --check) check=1 ;;
    --dry-run) dry=1 ;;
    --yes) yes=1 ;;
    --waive)
      [ "$#" -ge 2 ] || bad_usage "--waive needs <gate>=<reason>"
      case "$2" in *=*) ;; *) bad_usage "--waive needs <gate>=<reason>, got '$2'" ;; esac
      w_gate="${2%%=*}"
      # Control characters (tab, newline, escape...) become spaces so release.json stays valid JSON.
      w_reason="$(printf '%s' "${2#*=}" | tr '[:cntrl:]' ' ' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
      [ -n "$w_reason" ] || bad_usage "--waive $w_gate needs a reason a reader can check"
      [ "$w_gate" = readiness ] || gate_names | awk -v g="$w_gate" '$0 == g { found = 1 } END { exit !found }' ||
        bad_usage "unknown gate '$w_gate' (gates: readiness $(gate_names | tr '\n' ' '))"
      waivers="$waivers$w_gate=$w_reason
"
      shift ;;
    *) echo "$usage" >&2; exit 2 ;;
  esac
  shift
done

for pair in "STAGING_URL=$STAGING_URL" "PRODUCTION_URL=$PRODUCTION_URL" "ACCOUNT_ID=$ACCOUNT_ID" "REQUIRED_SECRETS=$REQUIRED_SECRETS"; do
  case "${pair#*=}" in *__[A-Z]*__*) die "${pair%%=*} still holds a placeholder (${pair#*=}): edit the ADAPT block of this script" ;; esac
done

# The live proof is retried: both variables must be whole numbers of at least 1, so the proof cannot be skipped.
attempts="${VERIFY_LIVE_ATTEMPTS:-18}"
delay="${VERIFY_LIVE_DELAY:-10}"
for pair in "VERIFY_LIVE_ATTEMPTS=$attempts" "VERIFY_LIVE_DELAY=$delay"; do
  case "${pair#*=}" in '' | *[!0-9]*) die "${pair%%=*} must be a whole number of at least 1, got '${pair#*=}'" ;; esac
  [ "${pair#*=}" -ge 1 ] || die "${pair%%=*} must be a whole number of at least 1, got '${pair#*=}'"
done
# verify-live.sh runs from the commit's checkout, where an ignored release.env does not exist: hand it the URLs.
export RELEASE_STAGING_URL="$STAGING_URL" RELEASE_PRODUCTION_URL="$PRODUCTION_URL"

waiver_reason() { printf '%s' "$waivers" | awk -F= -v g="$1" '$1 == g { sub(/^[^=]*=/, ""); print; exit }'; }
# json_fields <body> <key>...: one line per key with that top-level field of a JSON object, empty when the
# field is missing or is not a string of printable ASCII. It fails, printing why, when the body is not one
# JSON object or names a top-level key twice (a JSON reader would silently keep only one of the two).
# verify-live.sh carries the same reader.
json_fields() {
  printf '%s' "$1" | python3 -I -c '
import json, sys

class Pairs(list):
    pass

def fail(why):
    print(why)
    sys.exit(1)

def constant(name):
    raise ValueError(name + " is not a JSON value")

try:
    body = json.loads(sys.stdin.read(), object_pairs_hook=Pairs, parse_constant=constant)
except ValueError as error:
    fail("the body is not JSON: %s" % error)
if not isinstance(body, Pairs):
    fail("the body is not a JSON object")
keys = [key for key, _ in body]
repeated = sorted(set(key for key in keys if keys.count(key) > 1))
if repeated:
    fail("the body repeats the top-level key(s) " + " ".join(repeated))
fields = dict(body)
for key in sys.argv[1:]:
    value = fields.get(key)
    ok = isinstance(value, str) and all(" " <= ch <= "~" for ch in value)
    print(value if ok else "")
' "${@:2}"
}
json_escape() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
# waiver_ids: the "id" of every object in the "waivers" list of the JSON record on stdin, separated by
# spaces. It fails when the list is not a list of objects that each carry an id of printable ASCII.
waiver_ids() {
  python3 -I -c '
import json, sys
waivers = json.load(sys.stdin).get("waivers", [])
ids = [item.get("id") if isinstance(item, dict) else None for item in waivers] if isinstance(waivers, list) else [None]
if not all(isinstance(i, str) and i and all(" " < ch <= "~" for ch in i) for i in ids):
    sys.exit(1)
print(" ".join(ids))
'
}
# gate_verdict <commit> <target>: what the tag message says about the security gate, read from the record
# the mneves-security skill writes in deploy-gate mode for this exact commit and target. A missing record
# is stated, never refused: the gate is a release rule, not a guard of this script.
gate_verdict() {
  local unit_root="$root" record fields verdict="" ids="" blockers="" cur="$root" rest part
  [ "$UNIT" = "." ] || unit_root="$root/$UNIT"
  rest="${UNIT%/}/.scratch/security-gate/$1/$2.json"
  while [ -n "$rest" ]; do
    part="${rest%%/*}"
    if [ "$part" = "$rest" ]; then rest=""; else rest="${rest#*/}"; fi
    [ -z "$part" ] || [ "$part" = "." ] && continue
    cur="$cur/$part"
    if [ -L "$cur" ]; then echo "security gate: unreadable record"; return 0; fi
  done
  record="$unit_root/.scratch/security-gate/$1/$2.json"
  [ -f "$record" ] || { echo "security gate: none recorded"; return 0; }
  # A record that names another unit, commit or target than its path (a copy) is not this release's verdict.
  if fields="$(json_fields "$(cat "$record")" verdict blockers commit target unit)" \
    && [ "$(printf '%s\n' "$fields" | sed -n 3p)" = "$1" ] \
    && [ "$(printf '%s\n' "$fields" | sed -n 4p)" = "$2" ] \
    && { [ -z "$(printf '%s\n' "$fields" | sed -n 5p)" ] || [ "$(printf '%s\n' "$fields" | sed -n 5p)" = "$UNIT" ]; } \
    && ids="$(waiver_ids < "$record")"; then
    verdict="$(printf '%s\n' "$fields" | sed -n 1p)"
    blockers="$(printf '%s\n' "$fields" | sed -n 2p)"
  fi
  case "$verdict:$ids" in
    pass:) echo "security gate: PASS" ;;
    waived:?*) echo "security gate: WAIVED $ids" ;;
    block:*) echo "security gate: BLOCK${blockers:+ $blockers}" ;;
    *) echo "security gate: unreadable record" ;;
  esac
}

root="$(git rev-parse --show-toplevel 2>/dev/null)" || die "not inside a Git repository"
cd "$root"

# ---- Guards (Git and the live staging page; nothing is written) ----
# The remote's own answer: a local tracking ref can be stale, so it is never trusted. This also
# names the default branch, so nothing here hard-codes `main`.
symref="$(git ls-remote --symref origin HEAD)" || die "cannot reach origin"
default_ref="$(printf '%s\n' "$symref" | sed -n 's/^ref: \(refs\/heads\/[^[:space:]]*\)[[:space:]]*HEAD$/\1/p')"
remote_tip="$(printf '%s\n' "$symref" | awk '$2 == "HEAD" && $1 !~ /^ref:/ { print $1; exit }')"
[ -n "$default_ref" ] && [ "${#remote_tip}" -ge 40 ] || die "cannot read the default branch of origin"
default_branch="${default_ref#refs/heads/}"
git fetch --quiet origin "$default_branch" || die "cannot fetch $default_branch from origin"
git cat-file -e "$remote_tip^{commit}" 2>/dev/null || die "origin's $default_branch ($remote_tip) could not be fetched"

# Tags as origin has them, one "<commit><TAB><tag>" per line (annotated tags peeled to their commit).
remote_tags="$(git ls-remote --tags origin | awk -F'\t' '{
  ref = $2; peeled = (substr(ref, length(ref) - 2) == "^{}")
  if (peeled) ref = substr(ref, 1, length(ref) - 3)
  sub(/^refs\/tags\//, "", ref)
  if (peeled || !(ref in sha)) sha[ref] = $1
} END { for (t in sha) print sha[t] "\t" t }')"
tag_exists() { printf '%s\n' "$remote_tags" | awk -F'\t' -v t="$1" '$2 == t { found = 1 } END { exit !found }'; }
# Files of a commit are read into a variable first: a reader that stops early would kill `git show`
# with SIGPIPE, which pipefail reports as a missing file once the file outgrows the pipe buffer.
version_at() {
  local pkg
  pkg="$(git show "$1:package.json")" || return 1
  json_fields "$pkg" version
}
changelog_has() {
  local log
  log="$(git show "$1:CHANGELOG.md")" || return 1
  printf '%s\n' "$log" | grep -E "^## \\[${2//./\\.}\\]" > /dev/null
}

if [ "$target" = staging ]; then
  commit="$(git rev-parse HEAD)"
  [ "$commit" = "$remote_tip" ] || die "HEAD is not pushed: it differs from origin/$default_branch (${remote_tip:0:7})"
  version="$(version_at "$commit")" || die "package.json at ${commit:0:7} is not valid JSON"
  [ -n "$version" ] || die "package.json at ${commit:0:7} has no version"
  [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "package.json version at ${commit:0:7} must be X.Y.Z, got '$version'"
  changelog_has "$commit" "$version" || die "CHANGELOG.md has no '## [$version]' entry at ${commit:0:7}"
  ! tag_exists "v$version" || die "v$version already exists on origin (released to production): bump the version"
  last="$(printf '%s\n' "$remote_tags" | awk -F'\t' -v p="v$version-beta" 'index($2, p) == 1 { n = substr($2, length(p) + 1); if (n ~ /^[0-9]+$/ && n + 0 > max) max = n + 0 } END { print max + 0 }')"
  tag="v$version-beta$((last + 1))"
  url="$STAGING_URL"
  plan_tag="tag $tag"
else
  # The newest staging tag of the highest version on origin.
  staged_tag="$(printf '%s\n' "$remote_tags" | awk -F'\t' '$2 ~ /^v[0-9]+\.[0-9]+\.[0-9]+-beta[0-9]+$/ {
    split($2, p, /^v|\.|-beta/)
    printf "%06d.%06d.%06d.%06d\t%s\n", p[2], p[3], p[4], p[5], $2
  }' | sort | tail -1 | cut -f2)"
  [ -n "$staged_tag" ] || die "no staging tag (vX.Y.Z-betaN) on origin: release to staging first"
  commit="$(printf '%s\n' "$remote_tags" | awk -F'\t' -v t="$staged_tag" '$2 == t { print $1 }')"
  version="${staged_tag#v}"
  version="${version%-beta*}"
  git cat-file -e "$commit^{commit}" 2>/dev/null || git fetch --quiet origin "refs/tags/$staged_tag:refs/tags/$staged_tag" ||
    die "cannot fetch $staged_tag"
  ! tag_exists "v$version" || die "v$version already exists on origin: production already has this version"
  [ "$(version_at "$commit")" = "$version" ] || die "$staged_tag points at a commit whose package.json is not $version"
  changelog_has "$commit" "$version" || die "CHANGELOG.md has no '## [$version]' entry at $staged_tag"
  git merge-base --is-ancestor "$commit" "$remote_tip" || die "the staged commit ${commit:0:7} ($staged_tag) is not on origin/$default_branch"
  health="$(curl -fsS --max-time 20 "$STAGING_URL/health")" || die "cannot read $STAGING_URL/health"
  live="$(json_fields "$health" commit)" || die "$STAGING_URL/health: ${live:-cannot run python3}"
  [ -n "$live" ] || die "$STAGING_URL/health reports no commit"
  case "$live" in *[!0-9a-f]*) die "staging serves a value that is not a commit id: $live" ;; esac
  # A served id of 7 or more characters that starts the staged commit; anything else is another commit.
  case "$commit" in "$live"*) ;; *) die "staging serves $live, not the staged commit ${commit:0:7} ($staged_tag): restage before promoting" ;; esac
  [ "${#live}" -ge 7 ] || die "staging serves an id too short to name one commit: $live"
  tag="v$version"
  url="$PRODUCTION_URL"
  plan_tag="tag $tag (promotes $staged_tag)"
fi

short="$(git rev-parse --short=7 "$commit")"
# A tag left behind locally (an earlier failed push) would make the tag step fail after the deploy.
! git rev-parse -q --verify "refs/tags/$tag" > /dev/null ||
  die "the tag $tag already exists locally but not on origin: inspect it, then delete it with git"

say "Release plan"
echo "target $target"
echo "version $version"
echo "commit $commit"
echo "$plan_tag"
echo "url $url"
dirty="$(git status --porcelain --untracked-files=no | wc -l | tr -d ' ')"
[ "$dirty" -eq 0 ] || echo "note: $dirty uncommitted tracked file(s) in this checkout are NOT part of this release"

# ---- Runtime pin: the tools in use equal what the commit declares ----
pin_matches() { [ "$2" = "$1" ] || case "$2" in "$1".*) true ;; *) false ;; esac; }
check_pin() {
  local pkg pm_out pm_state pm nvm name want have
  pkg="$(git show "$commit:package.json")"
  pm_out="$(printf '%s' "$pkg" | python3 -I -c '
import json, sys

class Pairs(list):
    pass

def fail(why):
    print("ERR\t" + why)
    sys.exit(1)

def constant(name):
    raise ValueError(name + " is not a JSON value")

try:
    body = json.loads(sys.stdin.read(), object_pairs_hook=Pairs, parse_constant=constant)
except ValueError as error:
    fail("the body is not JSON: %s" % error)
if not isinstance(body, Pairs):
    fail("the body is not a JSON object")
keys = [key for key, _ in body]
repeated = sorted(set(key for key in keys if keys.count(key) > 1))
if repeated:
    fail("the body repeats the top-level key(s) " + " ".join(repeated))
fields = dict(body)
if "packageManager" not in fields or fields["packageManager"] is None:
    print("ABSENT")
    sys.exit(0)
value = fields["packageManager"]
if not isinstance(value, str) or not value or not all(" " <= ch <= "~" for ch in value):
    fail("packageManager must be a non-empty printable ASCII string")
print("SET\t" + value)
')" || die "package.json at $short: ${pm_out#ERR	}"
  pm_state="${pm_out%%	*}"
  pm=""
  [ "$pm_state" = SET ] && pm="${pm_out#SET	}"
  nvm="$({ git show "$commit:.nvmrc" 2> /dev/null || true; } | tr -d '[:space:]' | sed 's/^v//')"
  [ -n "$pm$nvm" ] || die "no runtime pin at $short: declare packageManager in package.json or add .nvmrc"
  if [ -n "$pm" ]; then
    case "$pm" in *@*) ;; *) die "runtime pin: packageManager must be <tool>@<version>, got '$pm'" ;; esac
    name="${pm%%@*}"; want="${pm#*@}"; want="${want%%+*}"
    case "$name" in
      npm | pnpm | yarn | bun) ;;
      *) die "runtime pin: unsupported packageManager '$name' (expected npm, pnpm, yarn, or bun)" ;;
    esac
    [[ "$want" =~ ^[0-9]+(\.[0-9]+){0,2}(-[0-9A-Za-z.-]+)?$ ]] ||
      die "runtime pin: invalid version '$want' in packageManager '$pm'"
    have="$("$name" --version)" || die "cannot run '$name --version'"
    pin_matches "$want" "$have" || die "runtime pin: $name $have does not match the pinned $want"
    echo "pin ok: $name $have"
  fi
  if [ -n "$nvm" ]; then
    have="$(node --version | sed 's/^v//')" || die "cannot run 'node --version'"
    pin_matches "$nvm" "$have" || die "runtime pin: node $have does not match the pinned $nvm"
    echo "pin ok: node $have"
  fi
}
check_pin

# ---- Readiness (snapshot the main checkout record before any build) ----
readiness_tmp="" work="" wrangler_err=""
cleanup() {
  [ -z "$readiness_tmp" ] || { rm -f "$readiness_tmp/readiness.json"; rmdir "$readiness_tmp"; }
  [ -z "$wrangler_err" ] || rm -f "$wrangler_err"
  [ -z "$work" ] || git -C "$root" worktree remove --force "$work" 2> /dev/null || true
}
trap cleanup EXIT

# readiness_fields <file> <tree>: the record's fields, one "key<TAB>value" line each (strings keep their
# quotes). The record is parsed as JSON and checked against its schema: required and optional
# keys at the top level, a list of waiver objects
# holding exactly control, owner, reason and expires, no key repeated in any object. A field nested
# deeper or packed beside another can therefore never stand in for a top-level one.
readiness_fields() {
  python3 -I -c '
import datetime, json, re, sys

KEYS = ("schema", "unit", "target", "catalog", "commit", "verdict", "open_blockers",
        "created_at", "valid_until")
OPTIONAL = ("tree", "independent_acceptance", "evidence", "reused_from")
WAIVER = ("control", "owner", "reason", "expires")
TEXT = re.compile(r"^[ !#-\[\]-~]+$")  # printable ASCII without quote or backslash
PATTERNS = {"target": re.compile(r"^(dev|staging|production)$"), "commit": re.compile(r"^[0-9a-f]+$")}
SHA = re.compile(r"^[0-9a-f]{40}$")
UTC = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")


def fail(why):
    print(why)
    sys.exit(1)


def pairs(items):
    seen = set()
    for key, _ in items:
        if key in seen:
            fail("duplicate %s key" % key)
        seen.add(key)
    return dict(items)


def constant(name):
    raise ValueError(name + " is not a JSON value")


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def timestamp(value, label):
    try:
        if not isinstance(value, str) or not UTC.fullmatch(value):
            raise ValueError("not canonical UTC")
        return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        fail("%s must be YYYY-MM-DDTHH:MM:SSZ with valid ranges" % label)


try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        record = json.load(handle, object_pairs_hook=pairs, parse_constant=constant)
except (ValueError, UnicodeDecodeError) as error:
    fail("the readiness record is not JSON: %s" % error)
if not isinstance(record, dict):
    fail("the readiness record is not a JSON object")
for key in record:
    if key not in KEYS + OPTIONAL and key != "waivers":
        fail("unknown readiness record key %s" % key)
for key in KEYS + ("waivers",):
    if key not in record:
        fail("missing %s key" % key)
for key in KEYS:
    value = record[key]
    if key in ("schema", "open_blockers"):
        ok = whole(value) and value >= 0
    elif key == "catalog":
        ok = whole(value) and value >= 1
    else:
        ok = isinstance(value, str) and bool(TEXT.match(value)) and bool(PATTERNS.get(key, TEXT).match(value))
    if not ok:
        fail("malformed %s value" % key)
if "tree" in record and (not isinstance(record["tree"], str) or not SHA.fullmatch(record["tree"]) or record["tree"] != sys.argv[2]):
    fail("tree must match the candidate tree")
if "independent_acceptance" in record and record["independent_acceptance"] not in ("pass", "fail", "blocked"):
    fail("malformed independent_acceptance value")
if record["target"] == "production" and record.get("independent_acceptance") != "pass":
    fail("production independent_acceptance must be pass")
if "evidence" in record and not isinstance(record["evidence"], dict):
    fail("evidence must be an object")
if "reused_from" in record and (not isinstance(record["reused_from"], str) or not SHA.fullmatch(record["reused_from"])):
    fail("reused_from must be a full lowercase 40-character SHA")
created = timestamp(record["created_at"], "created_at")
until = timestamp(record["valid_until"], "valid_until")
if not created < until or until - created > datetime.timedelta(hours=24):
    fail("valid_until must be after created_at and within 24 hours")
waivers = record["waivers"]
if not isinstance(waivers, list) or not all(isinstance(item, dict) for item in waivers):
    fail("waivers must be a list of waiver objects")
for waiver in waivers:
    for key in waiver:
        if key in KEYS:
            fail("waiver objects must not repeat %s; the record'"'"'s %s is their scope" % (key, key))
        if key not in WAIVER:
            fail("unknown waiver key %s" % key)
    if set(waiver) != set(WAIVER) or not all(isinstance(waiver[key], str) and waiver[key].strip() and TEXT.match(waiver[key]) for key in WAIVER):
        fail("every readiness waiver needs control, owner, reason and expires as text")
    expiry = timestamp(waiver["expires"], "a readiness waiver has expired (malformed expires)")
    if expiry <= created:
        fail("a readiness waiver has expired before created_at")
    if until > expiry:
        fail("valid_until exceeds a readiness waiver expiry")
for key in KEYS:
    value = record[key]
    print("%s\t%s" % (key, value if whole(value) else "\"%s\"" % value))
' "$1" "$2"
}
readiness_value() { printf '%s\n' "$readiness_data" | awk -F '\t' -v key="$1" '$1 == key { print $2 }'; }
readiness_error() { readiness_problem="$*"; return 1; }
check_readiness() {
  local record="$root/$UNIT/.scratch/readiness/$commit/$target.json" now created parent candidate_tree
  for parent in "$root/$UNIT/.scratch" "$root/$UNIT/.scratch/readiness" "$root/$UNIT/.scratch/readiness/$commit"; do
    [ ! -L "$parent" ] || { readiness_error "readiness parent is a symlink: $parent"; return 1; }
  done
  [ ! -L "$record" ] || { readiness_error "record is a symlink: $record"; return 1; }
  [ -e "$record" ] || { readiness_error "missing record: $record"; return 1; }
  [ -f "$record" ] || { readiness_error "record is not a regular file: $record"; return 1; }
  readiness_tmp="$(mktemp -d "${TMPDIR:-/tmp}/release-readiness.XXXXXX")" || { readiness_error "cannot create private snapshot"; return 1; }
  cp "$record" "$readiness_tmp/readiness.json" || { readiness_error "cannot copy readiness record"; return 1; }
  candidate_tree="$(git -C "$root" rev-parse "$commit^{tree}")" || { readiness_error "cannot resolve candidate tree"; return 1; }
  readiness_data="$(readiness_fields "$readiness_tmp/readiness.json" "$candidate_tree")" || { readiness_error "$readiness_data"; return 1; }
  [ "$(readiness_value schema)" = 1 ] || { readiness_error "schema must be 1"; return 1; }
  [ "$(readiness_value unit)" = "\"$(json_escape "$UNIT")\"" ] || { readiness_error "unit does not match $UNIT"; return 1; }
  [ "$(readiness_value target)" = "\"$target\"" ] || { readiness_error "target does not match $target"; return 1; }
  [ "$(readiness_value catalog)" = 3 ] || { readiness_error "catalog must be 3"; return 1; }
  [[ "$commit" =~ ^[0-9a-f]{40}$ ]] && [ "$(readiness_value commit)" = "\"$commit\"" ] || { readiness_error "commit must match the full 40-character lowercase SHA $commit"; return 1; }
  [ "$(readiness_value verdict)" = '"ready"' ] || { readiness_error "verdict must be ready"; return 1; }
  [ "$(readiness_value open_blockers)" = 0 ] || { readiness_error "open_blockers must be 0"; return 1; }
  created="$(readiness_value created_at)"
  readiness_until="$(readiness_value valid_until)"
  created="${created#\"}"; created="${created%\"}"
  readiness_until="${readiness_until#\"}"; readiness_until="${readiness_until%\"}"
  now="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || { readiness_error "cannot read UTC time"; return 1; }
  [[ ! "$created" > "$now" ]] || { readiness_error "created_at is in the future"; return 1; }
  [[ "$readiness_until" > "$now" ]] || { readiness_error "valid_until has expired"; return 1; }
  readiness_deadline="$readiness_until"
}

readiness_reason="$(waiver_reason readiness)"
if [ -n "$readiness_reason" ]; then
  echo "readiness: WAIVED: $readiness_reason"
  echo "WAIVED readiness: $readiness_reason"
  readiness_json="{\"status\": \"waived\", \"reason\": \"$(json_escape "$readiness_reason")\"}"
elif check_readiness; then
  echo "readiness: ready (valid until $readiness_until)"
  readiness_json="{\"status\": \"ready\", \"record\": \"readiness.json\", \"valid_until\": \"$(json_escape "$readiness_until")\"}"
else
  echo "readiness: NOT READY: $readiness_problem"
  [ "$check" -eq 1 ] || die "$readiness_problem; run the readiness gate for $target on $short or waive with --waive readiness=<reason>"
fi
[ "$check" -eq 0 ] || { echo; echo "guards passed (--check: nothing built, deployed or tagged; the remote was fetched and the live staging page may have been read)"; exit 0; }

# ---- Build and verify in a fresh checkout of the commit ----
export WRANGLER_SEND_METRICS=false CLOUDFLARE_ACCOUNT_ID="$ACCOUNT_ID"
export RELEASE_TARGET="$target" RELEASE_COMMIT="$commit"
run_dir="$root/.scratch/release/$tag-$(date +%Y%m%d-%H%M%S)"
work="$run_dir/worktree"
evidence="$run_dir/evidence"
mkdir -p "$evidence"
[ -z "$readiness_tmp" ] || cp "$readiness_tmp/readiness.json" "$evidence/readiness.json"
wrangler_err="$(mktemp "${TMPDIR:-/tmp}/release-wrangler.XXXXXX")"

say "Checkout of $short and a clean install"
git worktree add --quiet --detach "$work" "$commit"
cd "$work"
[ -x scripts/verify-live.sh ] || die "$short has no executable scripts/verify-live.sh: it predates this release flow"
PATH="$work/node_modules/.bin:$PATH"
npm ci --no-audit --no-fund < /dev/null

wrangler_env() { wrangler "$@" --env "$target"; }
# live_version: the version id serving 100% of the target Worker; fails when it cannot be read.
live_version() {
  local out
  out="$(wrangler_env deployments status --json 2> "$wrangler_err")" || return 1
  printf '%s' "$out" | tr -d ' \n\t' | tr '{' '\n' | { grep '"percentage":100[,}]' || true; } |
    sed -n 's/.*"version_id":"\([^"]*\)".*/\1/p' | head -1
}

say "Cloudflare account $ACCOUNT_ID"
whoami_out="$(wrangler whoami 2> "$wrangler_err")" || die "Cloudflare login check failed: $(cat "$wrangler_err")"
case "$whoami_out" in *"$ACCOUNT_ID"*) echo "account reachable" ;; *) die "logged in without access to the account $ACCOUNT_ID" ;; esac

say "Current $target deployment (the rollback target)"
previous=""
if previous="$(live_version)" && [ -n "$previous" ]; then
  echo "live version $previous"
elif grep -q "code: 10007" "$wrangler_err"; then
  echo "no $target Worker yet: this is its first deploy, so there is nothing to roll back to"
else
  die "cannot read the current deployment: $(cat "$wrangler_err")"
fi

say "Secrets on the $target Worker"
if [ "$REQUIRED_SECRETS" != none ]; then
  secrets_out="$(wrangler_env secret list --format json 2> "$wrangler_err")" ||
    { [ -z "$previous" ] && grep -q "not found" "$wrangler_err" && secrets_out="[]"; } ||
    die "cannot list secrets: $(cat "$wrangler_err")"
  flat="$(printf '%s' "$secrets_out" | tr -d ' \n\t')"
  missing=""
  for s in $REQUIRED_SECRETS; do
    case "$flat" in *"\"name\":\"$s\""*) ;; *) missing="$missing $s" ;; esac
  done
  [ -z "$missing" ] || die "missing secret(s) on the $target Worker:$missing"
  echo "secrets present: $REQUIRED_SECRETS"
else
  echo "no secrets required"
fi

say "Gates"
while IFS= read -r line; do
  [ -n "$line" ] || continue
  name="${line%%=*}"; cmd="${line#*=}"
  reason="$(waiver_reason "$name")"
  if [ -n "$reason" ]; then echo "WAIVED gate $name: $reason"; continue; fi
  echo "gate $name: $cmd"
  # stdin is closed so a gate cannot read the rest of the gate list.
  bash -c "$cmd" < /dev/null || die "gate $name failed ('$cmd'); fix it, or waive this one gate with --waive $name=<reason>"
done << GATE_LIST
$GATES
GATE_LIST

if [ "$dry" -eq 1 ]; then
  echo; echo "dry run passed: $tag ($short) verified; nothing deployed, no tag"
  exit 0
fi

if [ "$target" = production ] && [ "$yes" -eq 0 ]; then
  [ -t 0 ] || die "production needs --yes when not run from a terminal"
  read -r -p "Type 'production' to deploy $tag ($short) to $PRODUCTION_URL: " answer
  [ "$answer" = production ] || die "not confirmed"
fi

# ---- Deploy ----
say "Deploy $tag ($short) to $target"
if [ -z "$readiness_reason" ]; then
  deploy_now="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || die "cannot read UTC time before deploy"
  [[ "$readiness_deadline" > "$deploy_now" ]] || die "readiness record expired before deploy; run the readiness gate again"
fi
wrangler_env deploy --tag "$tag" --message "$tag $short" \
  --var "APP_COMMIT:$commit" --var "APP_VERSION:$version" --var "APP_ENV:$target" 2>&1 | tee "$evidence/deploy.log"
deployed="$(live_version)" || die "deployed, but cannot read the new version: $(cat "$wrangler_err")"
echo "deployed version $deployed"

rollback_hint() {
  echo >&2
  echo "The live checks failed: $tag is deployed but NOT tagged. Investigate, or roll back:" >&2
  if [ -n "$previous" ]; then
    echo "  wrangler rollback $previous --env $target -m \"rollback $tag\" -y" >&2
  else
    echo "  first $target deploy: there is no earlier version; fix forward and release again" >&2
  fi
  echo "Evidence: $evidence" >&2
  exit 1
}

# ---- Live proof (retried: a first deploy to a new hostname waits for DNS and its certificate) ----
say "Live checks against $url"
proved=0
n=0
while [ "$n" -lt "$attempts" ]; do
  n=$((n + 1))
  if EXPECT_COMMIT="$commit" EXPECT_VERSION="$version" scripts/verify-live.sh "$target" > "$evidence/verify-live.log" 2>&1; then proved=1; break; fi
  if [ "$n" -lt "$attempts" ]; then echo "verify-live attempt $n failed; retrying in ${delay}s"; sleep "$delay"; fi
done
cat "$evidence/verify-live.log"
[ "$proved" -eq 1 ] || rollback_hint

# ---- Tag (only after the proof; a pushed tag is never moved) ----
say "Tag $tag"
message="$target release $tag ($short); $(gate_verdict "$commit" "$target")"
echo "message: $message"
tag_failed=0
if git -C "$root" tag -a "$tag" "$commit" -m "$message" && git -C "$root" push --quiet origin "refs/tags/$tag"; then
  echo "pushed $tag"
else
  echo "release: $tag is live and passed its checks, but the tag was not pushed. Finish by hand:" >&2
  echo "  git tag -a $tag $commit -m '$message'; git push origin refs/tags/$tag" >&2
  tag_failed=1
fi

# ---- Evidence ----
waiver_json=""
while IFS= read -r line; do
  [ -n "$line" ] || continue
  waiver_json="$waiver_json${waiver_json:+,
    }{\"gate\": \"$(json_escape "${line%%=*}")\", \"reason\": \"$(json_escape "${line#*=}")\"}"
done << WAIVER_LIST
$waivers
WAIVER_LIST
if [ -n "$waiver_json" ]; then waiver_json="
    $waiver_json
  "; fi
cat > "$evidence/release.json" << JSON
{
  "target": "$(json_escape "$target")",
  "tag": "$(json_escape "$tag")",
  "version": "$(json_escape "$version")",
  "commit": "$(json_escape "$commit")",
  "deployedVersionId": "$(json_escape "$deployed")",
  "previousVersionId": "$(json_escape "$previous")",
  "waivers": [$waiver_json],
  "readiness": $readiness_json,
  "url": "$(json_escape "$url")",
  "releasedAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON
say "Released $tag to $target"
echo "release.json: $evidence/release.json"
cat "$evidence/release.json"
[ "$tag_failed" -eq 0 ] || exit 1
