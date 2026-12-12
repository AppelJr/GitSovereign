#!/usr/bin/env bash
# Fail-closed scan: missing source trees are an execution block, never a clean scan.
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SCAN_ROOT="${GIT_SOVEREIGN_SCAN_ROOT:-$DEFAULT_ROOT}"

if [[ ! -d "$SCAN_ROOT" ]]; then
  printf 'RNG_SCAN_ERROR=scan root is not a directory: %s\n' "$SCAN_ROOT" >&2
  exit 2
fi
SCAN_DIRS=()
for relative in backend/policy backend/evidence; do
  directory="$SCAN_ROOT/$relative"
  if [[ ! -d "$directory" ]]; then
    printf 'RNG_SCAN_ERROR=required source directory is missing: %s\n' "$relative" >&2
    exit 2
  fi
  if ! find "$directory" -type f -print -quit | grep -q .; then
    printf 'RNG_SCAN_ERROR=required source directory is empty: %s\n' "$relative" >&2
    exit 2
  fi
  SCAN_DIRS+=("$directory")
done
set +e
MATCHES="$(grep -rniE --include='*.js' --include='*.mjs' --include='*.cjs' --include='*.ts' --include='*.tsx' --include='*.py' 'Math\\.random|^[[:space:]]*import random([[:space:]]|$)|^[[:space:]]*from random import([[:space:]]|$)' "${SCAN_DIRS[@]}" 2>&1)"
GREP_STATUS=$?
set -e
if [[ "$GREP_STATUS" -eq 0 ]]; then
  printf '%s\n' "$MATCHES" >&2
  printf 'RNG_SCAN_RESULT=FAIL_NONCRYPTOGRAPHIC_RANDOMNESS\n' >&2
  exit 1
fi
if [[ "$GREP_STATUS" -ne 1 ]]; then
  printf 'RNG_SCAN_ERROR=grep exited %s: %s\n' "$GREP_STATUS" "$MATCHES" >&2
  exit 2
fi
printf 'RNG_SCAN_RESULT=PASS_NO_NONCRYPTOGRAPHIC_RANDOMNESS\n'
