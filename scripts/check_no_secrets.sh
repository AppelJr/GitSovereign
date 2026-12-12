#!/usr/bin/env bash
# Heuristic credential-pattern scanner for first-party source/configuration files; vendor source is commit-pinned.
# This is a detection guard, not a secret manager or proof of credential absence.
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SCAN_ROOT="${GIT_SOVEREIGN_SCAN_ROOT:-$DEFAULT_ROOT}"

if [[ ! -d "$SCAN_ROOT" ]]; then
  printf 'SECRET_SCAN_ERROR=scan root is not a directory: %s\n' "$SCAN_ROOT" >&2
  exit 2
fi

PATTERN="api[_-]?key[[:space:]]*[:=][[:space:]]*[\"'][a-zA-Z0-9]|sk-[a-zA-Z0-9]{20,}|secret[[:space:]]*[:=][[:space:]]*[\"'][^\"']{8,}|password[[:space:]]*[:=][[:space:]]*[\"'][^\"']+"

set +e
MATCHES="$(grep -rniE \
  --exclude-dir=.git \
  --exclude-dir=node_modules \
  --exclude-dir=vendor \
  --include='*.js' --include='*.mjs' --include='*.cjs' \
  --include='*.ts' --include='*.tsx' --include='*.py' \
  --include='*.json' --include='*.yaml' --include='*.yml' \
  --include='*.toml' --include='*.ini' --include='*.cfg' \
  "$PATTERN" "$SCAN_ROOT" 2>&1)"
GREP_STATUS=$?
set -e

if [[ "$GREP_STATUS" -eq 0 ]]; then
  printf '%s\n' "$MATCHES" >&2
  printf 'SECRET_SCAN_RESULT=FAIL_PATTERN_DETECTED\n' >&2
  exit 1
fi

if [[ "$GREP_STATUS" -ne 1 ]]; then
  printf 'SECRET_SCAN_ERROR=grep exited %s: %s\n' "$GREP_STATUS" "$MATCHES" >&2
  exit 2
fi

printf 'SECRET_SCAN_RESULT=PASS_NO_MATCHES_IN_SCANNED_EXTENSIONS\n'
