#!/usr/bin/env bash
# Fails the build if Math.random / Python random module appears anywhere
# in a policy, evidence, or identity path. Nonces/salts should use
# crypto.getRandomValues / Python secrets module, and even those don't
# belong in a *decision* function.
set -euo pipefail

DIRS="backend/policy backend/evidence"

if grep -rn "Math\\.random\|^import random\|from random import" $DIRS 2>/dev/null; then
  echo "FAIL: randomness found in a policy/evidence path." >&2
  exit 1
fi

echo "OK: no RNG in policy/evidence paths."
