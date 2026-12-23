#!/usr/bin/env bash
# Assess the folder this is started in: tools/readiness-check.sh [options] (see --help).
#
# Bun runs code named by the bunfig.toml, tsconfig.json and jsconfig.json of the folder it starts in, and
# loads that folder's .env, all before the checker's first line. The assessed folder may hold someone
# else's files, so start Bun in this folder and let the checker move to the assessed one.
set -euo pipefail

self=$(readlink -f -- "${BASH_SOURCE[0]}")
here=$(dirname -- "$self")
# Command substitution strips trailing newlines from a directory name.
READINESS_CHECK_DIR=$PWD
export READINESS_CHECK_DIR
cd -- "$here"
exec bun --bun "$here/readiness-check.ts" "$@"
