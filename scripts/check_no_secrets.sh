#!/usr/bin/env bash
# Fails the build if anything that looks like a hardcoded credential is
# committed. Run in CI before every merge.
set -euo pipefail

PATTERN='api[_-]?key\s*[:=]\s*["'"'"'][a-zA-Z0-9]|sk-[a-zA-Z0-9]{20,}|secret\s*[:=]\s*["'"'"'][^"'"'"']{8,}|password\s*[:=]\s*["'"'"'][^"'"'"']+'

if grep -rniE "$PATTERN" --include="*.js" --include="*.py" --include="*.json" --include="*.yaml" --include="*.yml"
     --exclude-dir=node_modules --exclude-dir=.git . ; then
  echo "FAIL: possible hardcoded secret found above." >&2
  exit 1
fi

echo "OK: no hardcoded secrets found."
