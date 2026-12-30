#!/usr/bin/env bash
# Scan GitSovereign-owned policy/evidence paths and first-party executable source trees.
# GateOne/Sovereignty-AI-Gate own their policy engines; those external repositories are not scanned here.
set -Eeuo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
ROOT_DIR="${GITSOVEREIGN_ROOT:-${GIT_SOVEREIGN_SCAN_ROOT:-$DEFAULT_ROOT}}"
cd "$ROOT_DIR"

REQUIRED_DIRS=(governance backend backend/evidence frontend .github integration integration/sovereignty-pipes/providers scripts)
for dir in "${REQUIRED_DIRS[@]}"; do
  if [[ ! -d "$dir" ]]; then
    printf 'status=NOT_RUN\\n'
    printf 'reason=Required policy/evidence/source directory is missing: %s\\n' "$dir" >&2
    printf '%s\\n' 'next=Restore the required repository path or explicitly revise the scanner scope; no clean result is claimed.' >&2
    exit 3
  fi
done

POLICY_ROOTS=(governance backend/evidence .github integration/sovereignty-pipes/providers)
SOURCE_ROOTS=(backend frontend integration scripts)
SOURCE_FILES=()
LIST_FILE="$(mktemp)"
trap 'rm -f -- "$LIST_FILE"' EXIT

for relative in "${SOURCE_ROOTS[@]}"; do
  directory="$ROOT_DIR/$relative"
  if ! find "$directory" -type f \\( -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.ts' -o -name '*.tsx' -o -name '*.py' \\) -print0 > "$LIST_FILE"; then
    printf 'status=NOT_RUN\\n' >&2
    printf 'reason=Unable to enumerate source root: %s\\n' "$relative" >&2
    exit 3
  fi
  mapfile -d '' -t FOUND_FILES < "$LIST_FILE"
  if [[ "${#FOUND_FILES[@]}" -eq 0 ]]; then
    printf 'status=NOT_RUN\\n' >&2
    printf 'reason=Required first-party source root has no scannable files: %s\\n' "$relative" >&2
    exit 3
  fi
  for file in "${FOUND_FILES[@]}"; do
    [[ "$file" == "$SCRIPT_DIR/check_no_rng_in_policy.sh" ]] || SOURCE_FILES+=("$file")
  done
done

PATTERN='Math\\.random|^[[:space:]]*(import[[:space:]]+random|from[[:space:]]+random[[:space:]]+import)'
MATCHES=""
if policy_matches="$(grep -rnE -- "$PATTERN" "${POLICY_ROOTS[@]}" 2>&1)"; then
  MATCHES+="$policy_matches"$'\\n'
else
  grep_status=$?
  if [[ "$grep_status" -ne 1 ]]; then
    printf 'status=FAIL_RECOVERABLE\\n' >&2
    printf 'reason=Policy/evidence grep exited %s: %s\\n' "$grep_status" "$policy_matches" >&2
    exit "$grep_status"
  fi
fi

for file in "${SOURCE_FILES[@]}"; do
  if file_matches="$(grep -nE -- "$PATTERN" "$file" 2>&1)"; then
    MATCHES+="$file:$file_matches"$'\\n'
  else
    grep_status=$?
    if [[ "$grep_status" -ne 1 ]]; then
      printf 'status=FAIL_RECOVERABLE\\n' >&2
      printf 'reason=Source grep exited %s for %s: %s\\n' "$grep_status" "$file" "$file_matches" >&2
      exit "$grep_status"
    fi
  fi
done

if [[ -n "$MATCHES" ]]; then
  printf '%s\\n' "$MATCHES" >&2
  printf '%s\\n' 'status=DENY_WITH_RECOVERY' >&2
  printf '%s\\n' 'reason=Non-cryptographic randomness was found in GitSovereign-owned policy/evidence/source paths.' >&2
  printf '%s\\n' 'next=Replace the listed source with an approved cryptographic source and rerun the scan.' >&2
  exit 4
fi

printf 'status=PASS\\n'
printf 'RNG_SCAN_SCOPE=governance,backend,frontend,.github,integration,scripts\\n'
printf 'RNG_SCAN_POLICY_ENGINE=EXTERNAL_NOT_SCANNED\\n'
printf 'result=No non-cryptographic RNG found in the declared GitSovereign scan scope.\\n'
