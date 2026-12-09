#!/usr/bin/env bash
# Fail closed when tracked source/config files contain credential-shaped values.
set -Eeuo pipefail

PATTERN="(api[_-]?key|secret|password)[[:space:]]*[:=][[:space:]]*['\"][^'\"]{8,}['\"]|(api[_-]?key|secret|password)[[:space:]]*[:=][[:space:]]*[A-Za-z0-9_./+=-]{16,}|(^|[^A-Za-z0-9])sk-(proj-|svcacct-)?[A-Za-z0-9_-]{20,}|Bearer[[:space:]]+[A-Za-z0-9._~+/-]{20,}"

set +e
grep -rniE \
  --exclude-dir=.git \
  --exclude-dir=node_modules \
  --exclude-dir=.venv \
  --exclude-dir=venv \
  --include='*.js' \
  --include='*.cjs' \
  --include='*.mjs' \
  --include='*.py' \
  --include='*.json' \
  --include='*.yaml' \
  --include='*.yml' \
  --include='*.toml' \
  --include='*.env' \
  "$PATTERN" .
scan_status=$?
set -e

case "$scan_status" in
  0)
    echo "FAIL: credential-shaped material found above." >&2
    exit 1
    ;;
  1)
    echo "SECRET_SCAN_RESULT=PASS"
    ;;
  *)
    echo "FAIL: secret scanner could not complete (grep exit $scan_status)." >&2
    exit "$scan_status"
    ;;
esac
