#!/usr/bin/env bash
# Rejects non-cryptographic RNG use in policy/evidence code.
# Missing optional target directories are reported; scanner errors fail closed.
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SCAN_ROOT="${GIT_SOVEREIGN_SCAN_ROOT:-$DEFAULT_ROOT}"

if [[ ! -d "$SCAN_ROOT" ]]; then
  printf 'RNG_SCAN_ERROR=scan root is not a directory: %s\n' "$SCAN_ROOT" >&2
  exit 2
fi

TARGETS=(backend/policy backend/evidence)
SCANNED=()
for relative in "${TARGETS[@]}"; do
  if [[ -d "$SCAN_ROOT/$relative" ]]; then
    SCANNED+=("$relative")
  else
    printf 'RNG_SCAN_SKIPPED_MISSING_DIRECTORY=%s\n' "$relative"
  fi
done

if [[ "${#SCANNED[@]}" -eq 0 ]]; then
  printf 'RNG_SCAN_ERROR=no configured policy/evidence directories exist\n' >&2
  exit 2
fi

PATTERN='Math\.random|(^|[[:space:]])import[[:space:]]+random([[:space:]]|$)|from[[:space:]]+random[[:space:]]+import'
for relative in "${SCANNED[@]}"; do
  set +e
  MATCHES="$(grep -rnE -- "$PATTERN" "$SCAN_ROOT/$relative" 2>&1)"
  GREP_STATUS=$?
  set -e

  case "$GREP_STATUS" in
    0)
      printf '%s\n' "$MATCHES" >&2
      printf 'RNG_POLICY_RESULT=FAIL_MATCH\n' >&2
      exit 1
      ;;
    1)
      ;;
    *)
      printf 'RNG_SCAN_ERROR=grep exited %s for %s: %s\n' "$GREP_STATUS" "$relative" "$MATCHES" >&2
      exit 2
      ;;
  esac
done

printf 'RNG_POLICY_RESULT=PASS_NO_MATCHES\n'
