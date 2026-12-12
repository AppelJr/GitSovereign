#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCANNER="$ROOT/scripts/check_no_secrets.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/clean" "$TMP/detected" "$TMP/detected/node_modules" "$TMP/detected/vendor"
printf 'const ordinary = "not-a-credential";\n' > "$TMP/clean/sample.js"
printf 'const api_key = "abc123";\n' > "$TMP/detected/sample.js"
printf 'const api_key = "ignored_dependency_fixture";\n' > "$TMP/detected/node_modules/ignored.js"
printf '%s\n' 'const password = "vendor_test_vector";' > "$TMP/detected/vendor/fixture.js"

CLEAN_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/clean" bash "$SCANNER")"
[[ "$CLEAN_OUTPUT" == *"SECRET_SCAN_RESULT=PASS_NO_MATCHES_IN_SCANNED_EXTENSIONS"* ]]

set +e
DETECTED_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/detected" bash "$SCANNER" 2>&1)"
DETECTED_STATUS=$?
set -e

if [[ "$DETECTED_STATUS" -eq 0 ]]; then
  printf 'TEST_FAIL=scanner accepted a known credential-pattern fixture\n%s\n' "$DETECTED_OUTPUT" >&2
  exit 1
fi
[[ "$DETECTED_OUTPUT" == *"SECRET_SCAN_RESULT=FAIL_PATTERN_DETECTED"* ]]

set +e
ERROR_OUTPUT="$(GIT_SOVEREIGN_SCAN_ROOT="$TMP/does-not-exist" bash "$SCANNER" 2>&1)"
ERROR_STATUS=$?
set -e
[[ "$ERROR_STATUS" -eq 2 ]]
[[ "$ERROR_OUTPUT" == *"SECRET_SCAN_ERROR="* ]]

printf 'SECRET_SCANNER_TESTS=PASS clean_detection_and_execution_error_cases\n'
