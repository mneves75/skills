#!/usr/bin/env bash
# Unified local gate runner mirroring the fast checks in .github/workflows/ci.yml.
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Marcus Neves
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$repo_root"

allow_missing_agentskills=0
for arg in "$@"; do
  case "$arg" in
    --allow-missing-agentskills) allow_missing_agentskills=1 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

if [ -x "$repo_root/tools/node_modules/.bin" ] || [ -d "$repo_root/tools/node_modules/.bin" ]; then
  PATH="$repo_root/tools/node_modules/.bin:$PATH"
fi
if [ -d "$repo_root/.scratch/skills-ref/bin" ]; then
  PATH="$repo_root/.scratch/skills-ref/bin:$PATH"
fi
export PATH

echo "==> Shell syntax"
for file in \
  tools/readiness-check.sh \
  skills/mneves-fable-orchestrator/tools/codex-lane \
  skills/mneves-fable-orchestrator/tools/codex-lane.test \
  .githooks/pre-commit \
  .githooks/pre-commit.test \
  tools/scripts/build-site.sh \
  tools/scripts/build-site.test \
  tools/scripts/check-all.sh \
  tools/scripts/check-site-copy.sh \
  tools/scripts/check-defaults-block.sh \
  tools/scripts/sync-pstack.sh \
  tools/scripts/sync-pstack.test \
  tools/scripts/statechart-runner.test \
  tools/scripts/init.sh \
  tools/scripts/init.test \
  tools/scripts/deploy.sh \
  tools/scripts/deploy.test.sh \
  skills/mneves-ship-deploy/assets/release.sh \
  skills/mneves-ship-deploy/assets/verify-live.sh \
  skills/mneves-ship-deploy/assets/release-guards.test.sh \
  skills/autoreview/scripts/test-review-harness; do
  bash -n "$file"
done

echo "==> Python syntax"
python3 -m py_compile \
  tools/scripts/frontmatter.py \
  tools/scripts/frontmatter.test.py \
  tools/scripts/eval_cli.py \
  tools/scripts/routing-eval.py \
  tools/scripts/routing-eval.test.py \
  tools/scripts/check-catalog-hygiene.py \
  tools/scripts/check-catalog-hygiene.test.py \
  tools/scripts/check-pr-evidence.py \
  tools/scripts/check-pr-evidence.test.py \
  tools/scripts/skill-route-hook.py \
  tools/scripts/skill-route-hook.test.py \
  tools/scripts/catalog-eval.py \
  tools/scripts/catalog-eval.test.py \
  tools/scripts/baseline-delta-eval.py \
  tools/scripts/baseline-delta-eval.test.py \
  tools/scripts/install-skills.py \
  tools/scripts/install-skills.test.py \
  skills/mneves-teach-back-srs/scripts/srs_db.py \
  tools/scripts/check-html-active.py \
  tools/scripts/changelog-rows.py \
  skills/mneves-ship-deploy/scripts/release-contract-check.py \
  skills/mneves-ship-deploy/scripts/run-tests.py \
  skills/mneves-ship-deploy/tests/test_release_contract_check.py \
  tools/scripts/check-readiness-catalog.py \
  tools/scripts/sync-pstack.py \
  skills/autoreview/scripts/test-review-harness.py \
  skills/babysit-pr/scripts/pr-wait \
  skills/babysit-pr/tests/test_pr_wait.py \
  skills/council/scripts/agy_member.py \
  skills/council/tests/test_agy_member.py \
  skills/mneves-motion-film/scripts/*.py \
  skills/mneves-motion-film/tests/test_pipeline.py

echo "==> ast-grep & JS syntax"
ast-grep scan --config sgconfig.yml .
node --check site/copy-command.js
node --check skills/security-audit/validate-findings.cjs
node --check skills/security-audit/validate-coverage-ledger.cjs

echo "==> tools/ typecheck, lint, test"
(cd tools && bun run typecheck && bun run lint && bun test)

echo "==> Catalog, defaults, readiness & eval guards"
python3 tools/scripts/check-catalog-hygiene.py
python3 tools/scripts/check-catalog-hygiene.test.py
bash tools/scripts/check-defaults-block.sh
bash tools/scripts/check-defaults-block.test
bash tools/scripts/check-readiness-catalog.test
python3 tools/scripts/routing-eval.py check
python3 tools/scripts/routing-eval.test.py
python3 tools/scripts/t3-usage.test.py
python3 tools/scripts/catalog-eval.py check
python3 tools/scripts/catalog-eval.py check --include-pstack --cases tools/catalog-eval/cases-hard.json
python3 tools/scripts/catalog-eval.py check --include-pstack --cases tools/catalog-eval/cases-router.json
python3 tools/scripts/catalog-eval.test.py
python3 tools/scripts/baseline-delta-eval.py check
python3 tools/scripts/baseline-delta-eval.test.py
python3 tools/scripts/install-skills.test.py
python3 tools/scripts/frontmatter.test.py

echo "==> Hook, PR evidence, Pages, site, deploy & skill tests"
python3 tools/scripts/check-pr-evidence.test.py
python3 tools/scripts/skill-route-hook.test.py
bash .githooks/pre-commit.test
bash tools/scripts/init.test
bash tools/scripts/build-site.test

echo "==> Generated site freshness (read-only)"
site_tmp="$(mktemp -d "${TMPDIR:-/tmp}/skills-site-check.XXXXXX")"
trap 'rm -rf -- "$site_tmp"' EXIT
for rel in HOWTO.md CHANGELOG.md site/index.html \
  tools/scripts/build-site.sh tools/scripts/check-html-active.py tools/scripts/changelog-rows.py; do
  mkdir -p "$site_tmp/$(dirname "$rel")"
  cp "$repo_root/$rel" "$site_tmp/$rel"
done
ln -s "$repo_root/tools/node_modules" "$site_tmp/tools/node_modules"
(cd "$site_tmp" && bash tools/scripts/build-site.sh >/dev/null)
for generated in site/howto.html site/index.html; do
  if ! cmp -s "$repo_root/$generated" "$site_tmp/$generated"; then
    echo "Stale generated file: $generated (run tools/scripts/build-site.sh and commit)" >&2
    if ! diff -u "$repo_root/$generated" "$site_tmp/$generated" >"$site_tmp/site.diff"; then
      head -n 40 "$site_tmp/site.diff" >&2
    fi
    exit 1
  fi
done

bash tools/scripts/deploy.test.sh
python3 tools/scripts/check-pages.test.py
bash skills/mneves-fable-orchestrator/tools/codex-lane.test
python3 skills/babysit-pr/tests/test_pr_wait.py
python3 skills/council/tests/test_agy_member.py
python3 skills/mneves-teach-back-srs/tests/test_srs_db.py
node skills/security-audit/validate-findings.test.cjs
node skills/security-audit/validate-coverage-ledger.test.cjs
python3 skills/mneves-ship-deploy/scripts/run-tests.py
bash skills/mneves-ship-deploy/assets/release-guards.test.sh
bash tools/scripts/statechart-runner.test

if command -v agentskills >/dev/null 2>&1; then
  echo "==> agentskills validate & pstack sync test"
  printf '%s\0' skills/*/ collections/*/skills/*/ | xargs -0 -n1 -P4 agentskills validate
  bash tools/scripts/sync-pstack.test
elif [ "$allow_missing_agentskills" -eq 1 ]; then
  echo "==> agentskills validate and sync-pstack.test skipped (--allow-missing-agentskills)"
else
  echo "agentskills not on PATH; run tools/scripts/init.sh or pass --allow-missing-agentskills" >&2
  exit 1
fi

echo "check-all OK"
