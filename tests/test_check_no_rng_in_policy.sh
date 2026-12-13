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
  printf '%s\n' "$output"
  if [[ "$actual" -ne "$expected" ]]; then
    printf 'FAIL: expected exit %s, received %s\n' "$expected" "$actual" >&2
    return 1
  fi
  RESULT_OUTPUT="$output"
}

missing_root="$TMP_ROOT/missing"
mkdir -p "$missing_root"
run_expect 3 env GITSOVEREIGN_ROOT="$missing_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=NOT_RUN"* ]] || { echo "FAIL: missing paths were not marked NOT_RUN" >&2; exit 1; }
echo "PASS: missing scan paths are NOT_RUN"

clean_root="$TMP_ROOT/clean"
mkdir -p "$clean_root/governance" "$clean_root/backend/evidence" "$clean_root/.github" "$clean_root/integration/sovereignty-pipes/providers"
run_expect 0 env GITSOVEREIGN_ROOT="$clean_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=PASS"* ]] || { echo "FAIL: clean scan did not report PASS" >&2; exit 1; }
echo "PASS: clean policy/evidence scan"

printf '%s\n' 'import random' > "$clean_root/governance/forbidden.py"
run_expect 4 env GITSOVEREIGN_ROOT="$clean_root" bash "$SCANNER"
[[ "$RESULT_OUTPUT" == *"status=DENY_WITH_RECOVERY"* ]] || { echo "FAIL: forbidden RNG was not denied with recovery" >&2; exit 1; }
echo "PASS: forbidden RNG is denied with recovery"
