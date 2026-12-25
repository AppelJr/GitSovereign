#!/usr/bin/env bash
set -Ee -u

ROOT="$(git rev-parse --show-toplevel)"
EXPECTED_NOBLE_HASHES_COMMIT="c8d739c12a1cde9b4431b3f3115a3fa2282479dc"
SUBMODULE_DIR="$ROOT/vendor/noble-hashes"

git -C "$ROOT" submodule update --init --recursive
git -C "$ROOT" submodule foreach --recursive 'git switch -C "ci-${GITHUB_RUN_ID:-local}"'

actual_commit="$(git -C "$SUBMODULE_DIR" rev-parse HEAD)"
if [[ "$actual_commit" != "$EXPECTED_NOBLE_HASHES_COMMIT" ]]; then
  printf 'NOBLE_HASHES_PIN_MISMATCH expected=%s actual=%s\n' \
    "$EXPECTED_NOBLE_HASHES_COMMIT" "$actual_commit" >&2
  exit 1
fi

test -f "$SUBMODULE_DIR/package-lock.json"
test -f "$SUBMODULE_DIR/tsconfig.json"

npm ci --prefix "$SUBMODULE_DIR" --ignore-scripts --no-audit --no-fund
npm run build --prefix "$SUBMODULE_DIR"

BLAKE3_MODULE="$SUBMODULE_DIR/blake3.js"
test -f "$BLAKE3_MODULE"

node - "$BLAKE3_MODULE" <<'NODE'
'use strict';
const modulePath = process.argv[2];
const { blake3 } = require(modulePath);
if (typeof blake3 !== 'function') {
  throw new Error('Pinned noble-hashes build does not export blake3()');
}
const digest = Buffer.from(blake3(new Uint8Array(), { dkLen: 32 })).toString('hex');
const expected = 'af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262';
if (digest !== expected) {
  throw new Error(`BLAKE3 empty-input known vector mismatch: ${digest}`);
}
console.log(`NOBLE_HASHES_COMMIT=${require('node:child_process').execFileSync('git', ['-C', require('node:path').dirname(modulePath), 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()}`);
console.log('BLAKE3_BUILD_AND_KNOWN_VECTOR=PASS');
NODE
