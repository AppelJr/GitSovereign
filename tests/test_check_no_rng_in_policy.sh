#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCANNER="$ROOT/scripts/check_no_rng_in_policy.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/clean/backend/policy" "$TMP/clean/backend/evidence"
printf 'const ok = true;\\n' > "$TMP/clean/backend/policy/policy.js"
printf 'module.exports = {};\\n' > "$TMP/clean/backend/evidence/ledger.js"
CLEAN_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/clean" bash "$SCANNER")"
[[ "$CLEAN_OUTPUT" == *"RNG_SCAN_RESULT=PASS_NO_NONCRYPTOGRAPHIC_RANDOMNESS"* ]]
printf 'const value = Math.random();\\n' > "$TMP/clean/backend/policy/policy.js"
set +e
DETECTED_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/clean" bash "$SCANNER" 2>&1)"
DETECTED_STATUS=$?
set -e
[[ "$DETECTED_STATUS" -eq 1 ]]
[[ "$DETECTED_OUTPUT" == *"RNG_SCAN_RESULT=FAIL_NONCRYPTOGRAPHIC_RANDOMNESS"* ]]
mkdir -p "$TMP/missing/backend/evidence"
printf 'module.exports = {};\\n' > "$TMP/missing/backend/evidence/ledger.js"
set +e
MISSING_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/missing" bash "$SCANNER" 2>&1)"
MISSING_STATUS=$?
set -e
[[ "$MISSING_STATUS" -eq 2 ]]
[[ "$MISSING_OUTPUT" == *"RNG_SCAN_ERROR=required source directory is missing: backend/policy"* ]]
printf 'POLICY_RNG_SCANNER_TESTS=PASS clean_detection_and_missing_source_cases\\n'
