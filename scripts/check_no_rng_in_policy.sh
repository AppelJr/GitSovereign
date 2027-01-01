#!/usr/bin/env bash
# Scan policy/evidence paths without suppressing diagnostics or treating missing paths as PASS.
set -Eeuo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="${GITSOVEREIGN_ROOT:-$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)}"
cd "$ROOT_DIR"

# The registry and adapter contract live at integration/sovereignty-pipes/.
# There is intentionally no providers/ subtree in this repository: provider
# drivers are owned by GateOne and are not duplicated here.
DIRS=(governance backend/evidence .github integration/sovereignty-pipes)
for dir in "${DIRS[@]}"; do
  if [[ ! -d "$dir" ]]; then
    printf 'status=NOT_RUN\n'
    printf 'reason=Required policy/evidence/identity scan directory is missing: %s\n' "$dir" >&2
    printf '%s\n' 'next=Restore the required repository policy/evidence/identity path or update the scanner scope explicitly; no clean result is claimed.' >&2
    exit 3
  fi
done

if matches="$(grep -rnE -- 'Math\.random|^[[:space:]]*(import[[:space:]]+random|from[[:space:]]+random[[:space:]]+import)' "${DIRS[@]}")"; then
  printf '%s\n' "$matches" >&2
  printf '%s\n' 'status=DENY_WITH_RECOVERY' >&2
  printf '%s\n' 'reason=Non-cryptographic randomness was found in policy/evidence paths.' >&2
  printf '%s\n' 'next=Replace the listed source with the approved cryptographic source and rerun the scan.' >&2
  exit 4
else
  grep_status=$?
  if [[ "$grep_status" -eq 1 ]]; then
    printf '%s\n' 'status=PASS'
    printf '%s\n' 'result=No non-cryptographic RNG found in governance, evidence, CI-policy, or provider-identity paths.'
  else
    printf 'status=FAIL_RECOVERABLE\n' >&2
    printf 'reason=grep exited %s while scanning policy/evidence paths.\n' "$grep_status" >&2
    printf '%s\n' 'next=Inspect the visible filesystem/permission diagnostic and rerun.' >&2
    exit "$grep_status"
  fi
fi
