#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SCANNER="$ROOT_DIR/scripts/check_no_rng_in_policy.sh"
TMP_ROOT="$(mktemp -d)"
trap 'rm -r -- "$TMP_ROOT"' EXIT

run_expect() {
  local expected="$1"
  shift
  local output
  local actual=0
  if output="$("$@" 2>&1)"; then
    actual=0
  else
    actual=$?
  fi
  printf '%s\\n' "$output"
  if [[ "$actual" -ne "$expected" ]]; then
    printf 'FAIL: expected exit %s, received %s\\n' "$expected" "$actual" >&2
    return 1
  fi
  RESULT_OUTPUT="$output"
}

make_fixture() {
  local root="$1"
  mkdir -p "$root/governance" "$root/backend/evidence" "$root/.github" "$root/integration/sovereignty-pipes/providers"
  for source_root in backend frontend integration scripts; do
    mkdir -p "$root/$source_root"
    printf 'const safe = true;\\n' > "$root/$source_root/fixture.js"
  done
}

missing_root="$TMP_ROOT/missing-root"
mkdir -p "$missing_root"
run_expect 3 env GITSOVEREIGN_ROOT="$missing_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=NOT_RUN"* ]] || { echo "FAIL: missing root was not marked NOT_RUN" >&2; exit 1; }
echo "PASS: missing root fails closed"

clean_root="$TMP_ROOT/clean"
make_fixture "$clean_root"
run_expect 0 env GITSOVEREIGN_ROOT="$clean_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=PASS"* ]] || { echo "FAIL: clean scan did not report PASS" >&2; exit 1; }
[[ "$RESULT_OUTPUT" == *"RNG_SCAN_POLICY_ENGINE=EXTERNAL_NOT_SCANNED"* ]] || { echo "FAIL: external policy boundary missing" >&2; exit 1; }
echo "PASS: clean policy/evidence/source scan"

printf 'const value = Math.random();\\n' > "$clean_root/frontend/dashboard.js"
printf '%s\\n' 'import random' > "$clean_root/governance/forbidden.py"
run_expect 4 env GIT_SOVEREIGN_SCAN_ROOT="$clean_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=DENY_WITH_RECOVERY"* ]] || { echo "FAIL: forbidden RNG was not denied" >&2; exit 1; }
echo "PASS: non-cryptographic RNG is denied"

missing_policy="$TMP_ROOT/missing-policy"
make_fixture "$missing_policy"
rm -rf "$missing_policy/integration/sovereignty-pipes/providers"
run_expect 3 env GITSOVEREIGN_ROOT="$missing_policy" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=NOT_RUN"* ]] || { echo "FAIL: missing policy path was not marked NOT_RUN" >&2; exit 1; }
echo "PASS: missing policy path fails closed"

missing_source="$TMP_ROOT/missing-source"
make_fixture "$missing_source"
rm -rf "$missing_source/frontend"
run_expect 3 env GITSOVEREIGN_ROOT="$missing_source" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=NOT_RUN"* ]] || { echo "FAIL: missing source root was not marked NOT_RUN" >&2; exit 1; }
echo "PASS: missing source root fails closed"

empty_source="$TMP_ROOT/empty-source"
make_fixture "$empty_source"
rm -f "$empty_source/scripts/fixture.js"
run_expect 3 env GITSOVEREIGN_ROOT="$empty_source" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=NOT_RUN"* ]] || { echo "FAIL: empty source root was not marked NOT_RUN" >&2; exit 1; }
echo "PASS: empty source root fails closed"

printf 'POLICY_RNG_SCANNER_TESTS=PASS combined_policy_evidence_source_and_fail_closed_cases\\n'
