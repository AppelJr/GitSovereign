'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { EvidenceLedger, canonicalJSON, canonicalHash } = require('../backend/evidence/ledger');
const { blake3 } = require('../vendor/noble-hashes/blake3.js');

function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'git-sovereign-ledger-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return { dir, file: path.join(dir, 'audit', 'events.jsonl') };
}

test('canonical JSON sorts object keys recursively', () => {
  assert.equal(canonicalJSON({ z: 1, a: { y: 2, b: 3 } }), '{"a":{"b":3,"y":2},"z":1}');
  assert.equal(canonicalHash({ a: 1, b: 2 }), canonicalHash({ b: 2, a: 1 }));
});

test('BLAKE3 implementation matches the official empty-input digest and emits 512 bits', () => {
  const digest256 = Buffer.from(blake3(new Uint8Array(), { dkLen: 32 })).toString('hex');
  const digest512 = Buffer.from(blake3(new Uint8Array(), { dkLen: 64 })).toString('hex');
  assert.equal(digest256, 'af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262');
  assert.equal(digest512.length, 128);
  assert.match(canonicalHash({}), /^blake3-512:[0-9a-f]{128}$/);
});

test('rejects unsupported and circular JSON values', () => {
  assert.throws(() => canonicalJSON({ value: undefined }), /Undefined/);
  assert.throws(() => canonicalJSON({ value: Number.NaN }), /finite/);
  const circular = {}; circular.self = circular;
  assert.throws(() => canonicalJSON(circular), /circular/);
});

test('creates a private ledger and appends a hash-chained event', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  const first = ledger.append({ who: 'test', what: 'create', result: 'PASS' });
  assert.equal(first.sequence, 1);
  assert.equal(first.previous_hash, null);
  assert.match(first.event_hash, /^blake3-512:[0-9a-f]{128}$/);
  assert.equal(fs.statSync(file).mode & 0o777, 0o600);
  assert.deepEqual(ledger.verifyDetailed(), { valid: true, count: 1, head_hash: first.event_hash });
});

test('appends subsequent events with sequence and previous hash', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  const first = ledger.append({ action: 'one' });
  const second = ledger.append({ action: 'two' });
  assert.equal(second.sequence, 2);
  assert.equal(second.previous_hash, first.event_hash);
  assert.equal(ledger.verifyChain(), true);
});

test('does not permit caller override of reserved chain fields', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  for (const key of ['sequence', 'previous_hash', 'timestamp', 'event_hash']) {
    assert.throws(() => ledger.append({ [key]: 'forged' }), /Reserved ledger field/);
  }
});

test('detects tampered record content', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  ledger.append({ action: 'original' });
  const record = JSON.parse(fs.readFileSync(file, 'utf8'));
  record.action = 'tampered';
  fs.writeFileSync(file, `${JSON.stringify(record)}\n`);
  assert.equal(ledger.verifyChain(), false);
  assert.throws(() => ledger.append({ action: 'next' }), /integrity failure/);
});

test('detects broken previous-hash linkage', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  ledger.append({ action: 'one' });
  ledger.append({ action: 'two' });
  const rows = fs.readFileSync(file, 'utf8').trim().split('\n').map(JSON.parse);
  rows[1].previous_hash = null;
  fs.writeFileSync(file, `${rows.map(JSON.stringify).join('\n')}\n`);
  assert.equal(ledger.verifyDetailed().error, 'PREVIOUS_HASH_MISMATCH');
});

test('rejects incomplete trailing records', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  ledger.append({ action: 'one' });
  fs.appendFileSync(file, '{partial');
  assert.equal(ledger.verifyDetailed().valid, false);
});

test('rejects a symlink ledger path', (t) => {
  const { dir } = fixture(t);
  const target = path.join(dir, 'target');
  const link = path.join(dir, 'link');
  fs.writeFileSync(target, '');
  fs.symlinkSync(target, link);
  assert.throws(() => new EvidenceLedger(link));
});

test('recent returns newest first and validates the chain', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  ledger.append({ action: 'one' });
  ledger.append({ action: 'two' });
  assert.deepEqual(ledger.recent(1).map((row) => row.action), ['two']);
  assert.deepEqual(ledger.recent(0), []);
  assert.throws(() => ledger.recent(-1), RangeError);
});

test('refuses append when a lock already exists', (t) => {
  const { file } = fixture(t);
  const ledger = new EvidenceLedger(file);
  fs.writeFileSync(`${file}.lock`, 'external\n', { mode: 0o600 });
  assert.throws(() => ledger.append({ action: 'blocked' }), /locked/);
});
