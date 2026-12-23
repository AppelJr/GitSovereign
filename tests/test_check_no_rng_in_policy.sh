#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCANNER="$ROOT/scripts/check_no_rng_in_policy.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/scripts" "$TMP/backend/evidence"
cp "$SCANNER" "$TMP/scripts/check_no_rng_in_policy.sh"
printf 'const stable = 42;\n' > "$TMP/backend/evidence/clean.js"

CLEAN_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP" bash "$TMP/scripts/check_no_rng_in_policy.sh")"
[[ "$CLEAN_OUTPUT" == *"RNG_POLICY_RESULT=PASS_NO_MATCHES"* ]]

printf 'const value = Math.random();\n' > "$TMP/backend/evidence/unsafe.js"
set +e
MATH_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP" bash "$TMP/scripts/check_no_rng_in_policy.sh" 2>&1)"
MATH_STATUS=$?
set -e
[[ "$MATH_STATUS" -eq 1 ]]
[[ "$MATH_OUTPUT" == *"RNG_POLICY_RESULT=FAIL_MATCH"* ]]

rm "$TMP/backend/evidence/unsafe.js"
printf 'import random\n' > "$TMP/backend/evidence/unsafe.py"
set +e
PYTHON_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP" bash "$TMP/scripts/check_no_rng_in_policy.sh" 2>&1)"
PYTHON_STATUS=$?
set -e
[[ "$PYTHON_STATUS" -eq 1 ]]
[[ "$PYTHON_OUTPUT" == *"RNG_POLICY_RESULT=FAIL_MATCH"* ]]

rm -rf "$TMP/backend/evidence"
set +e
MISSING_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP" bash "$TMP/scripts/check_no_rng_in_policy.sh" 2>&1)"
MISSING_STATUS=$?
set -e
[[ "$MISSING_STATUS" -eq 2 ]]
[[ "$MISSING_OUTPUT" == *"RNG_SCAN_ERROR="* ]]

printf 'RNG_SCANNER_TESTS=PASS clean_detection_and_missing-target-error_cases\n'
