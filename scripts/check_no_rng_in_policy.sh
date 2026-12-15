#!/usr/bin/env bash
# Scan every first-party executable source tree owned by GitSovereign.
# GateOne/Sovereignty-AI-Gate own policy evaluation; this repository does not
# claim to scan or certify those external policy engines.
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SCAN_ROOT="${GIT_SOVEREIGN_SCAN_ROOT:-$DEFAULT_ROOT}"

if [[ ! -d "$SCAN_ROOT" ]]; then
  printf 'RNG_SCAN_ERROR=scan root is not a directory: %s\n' "$SCAN_ROOT" >&2
  exit 2
fi

SOURCE_ROOTS=(backend frontend integration scripts)
SOURCE_FILES=()
LIST_FILE="$(mktemp)"
trap 'rm -f "$LIST_FILE"' EXIT

for relative in "${SOURCE_ROOTS[@]}"; do
  directory="$SCAN_ROOT/$relative"
  if [[ ! -d "$directory" ]]; then
    printf 'RNG_SCAN_ERROR=required first-party source root is missing: %s\n' "$relative" >&2
    exit 2
  fi
  if ! find "$directory" -type f \( -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.ts' -o -name '*.tsx' -o -name '*.py' \) -print0 > "$LIST_FILE"; then
    printf 'RNG_SCAN_ERROR=unable to enumerate source root: %s\n' "$relative" >&2
    exit 2
  fi
  mapfile -d '' -t FOUND_FILES < "$LIST_FILE"
  if [[ "${#FOUND_FILES[@]}" -eq 0 ]]; then
    printf 'RNG_SCAN_ERROR=required first-party source root has no scannable source files: %s\n' "$relative" >&2
    exit 2
  fi
  SOURCE_FILES+=("${FOUND_FILES[@]}")
done

MATCH_COUNT=0
for file in "${SOURCE_FILES[@]}"; do
  if MATCHES="$(grep -nE 'Math\.random|^[[:space:]]*import random([[:space:]]|$)|^[[:space:]]*from random import([[:space:]]|$)' "$file" 2>&1)"; then
    printf '%s\n' "$MATCHES" >&2
    MATCH_COUNT=$((MATCH_COUNT + 1))
  else
    GREP_STATUS=$?
    if [[ "$GREP_STATUS" -ne 1 ]]; then
      printf 'RNG_SCAN_ERROR=grep exited %s for %s: %s\n' "$GREP_STATUS" "$file" "$MATCHES" >&2
      exit 2
    fi
  fi
done

if [[ "$MATCH_COUNT" -gt 0 ]]; then
  printf 'RNG_SCAN_RESULT=FAIL_NONCRYPTOGRAPHIC_RANDOMNESS\n' >&2
  exit 1
fi

printf 'RNG_SCAN_SCOPE=backend,frontend,integration,scripts\n'
printf 'RNG_SCAN_POLICY_ENGINE=EXTERNAL_NOT_SCANNED\n'
printf 'RNG_SCAN_SOURCE_FILES=%s\n' "${#SOURCE_FILES[@]}"
printf 'RNG_SCAN_RESULT=PASS_NO_NONCRYPTOGRAPHIC_RANDOMNESS_IN_SCOPED_SOURCE\n'
