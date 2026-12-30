'use strict';

// Git-Sovereign evidence ledger.
// Append-only JSONL with canonical BLAKE3-512 hash chaining. This is an
// integrity mechanism, not a signature, remote anchor, or authorization system.

const { blake3 } = require('../../vendor/noble-hashes/blake3.js');
const fs = require('node:fs');
const path = require('node:path');
const { parseStrictJSON } = require('./strict-json');

const GENESIS_HASH = null;
const MAX_EVENT_BYTES = 64 * 1024;
const RESERVED_KEYS = new Set(['sequence', 'previous_hash', 'timestamp', 'event_hash']);

function normalizeJson(value, seen = new Set()) {
  if (value === null || typeof value === 'string' || typeof value === 'boolean') return value;
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) throw new TypeError('Evidence values must contain finite numbers');
    return value;
  }
  if (Array.isArray(value)) {
    if (seen.has(value)) throw new TypeError('Evidence values must not be circular');
    seen.add(value);
    const out = value.map((item) => normalizeJson(item, seen));
    seen.delete(value);
    return out;
  }
  if (typeof value === 'object') {
    if (Object.getPrototypeOf(value) !== Object.prototype && Object.getPrototypeOf(value) !== null) {
      throw new TypeError('Evidence objects must be plain JSON objects');
    }
    if (seen.has(value)) throw new TypeError('Evidence values must not be circular');
    seen.add(value);
    const out = Object.create(null);
    for (const key of Object.keys(value).sort()) {
      if (value[key] === undefined) throw new TypeError(`Undefined evidence value: ${key}`);
      out[key] = normalizeJson(value[key], seen);
    }
    seen.delete(value);
    return out;
  }
  throw new TypeError(`Unsupported evidence value type: ${typeof value}`);
}

function canonicalJSON(value) {
  return JSON.stringify(normalizeJson(value));
}

function canonicalHash(value) {
  const digest = blake3(new TextEncoder().encode(canonicalJSON(value)), { dkLen: 64 });
  return `blake3-512:${Buffer.from(digest).toString('hex')}`;
}

function writeAll(fd, data) {
  const bytes = Buffer.isBuffer(data) ? data : Buffer.from(data, 'utf8');
  let offset = 0;
  while (offset < bytes.length) {
    const written = fs.writeSync(fd, bytes, offset, bytes.length - offset, null);
    if (!Number.isInteger(written) || written <= 0) throw new Error('Evidence write made no forward progress');
    offset += written;
  }
}

function safeOpenLedger(filePath) {
  const flags = fs.constants.O_RDWR | fs.constants.O_CREAT | fs.constants.O_APPEND | (fs.constants.O_NOFOLLOW || 0);
  const fd = fs.openSync(filePath, flags, 0o600);
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile()) throw new Error('Evidence ledger path is not a regular file');
    fs.fchmodSync(fd, 0o600);
    return fd;
  } catch (error) {
    fs.closeSync(fd);
    throw error;
  }
}

class EvidenceLedger {
  constructor(filePath) {
    if (filePath !== undefined && (typeof filePath !== 'string' || filePath.trim() === '')) {
      throw new TypeError('filePath must be a non-empty string');
    }
    this.filePath = path.resolve(filePath || path.join(__dirname, 'evidence.log.blake3-512.jsonl'));
    fs.mkdirSync(path.dirname(this.filePath), { recursive: true, mode: 0o700 });
    const fd = safeOpenLedger(this.filePath);
    fs.closeSync(fd);
  }

  _readAll() {
    const fd = safeOpenLedger(this.filePath);
    try {
      const rawBytes = fs.readFileSync(fd);
      if (!rawBytes.length) return [];
      const raw = new TextDecoder('utf-8', { fatal: true }).decode(rawBytes);
      if (!raw.endsWith('\n')) throw new Error('Evidence ledger has an incomplete trailing record');
      return raw.slice(0, -1).split('\n').map((line, index) => {
        try {
          if (Buffer.byteLength(line, 'utf8') > MAX_EVENT_BYTES) throw new Error('record exceeds maximum size');
          const event = parseStrictJSON(line);
          if (!event || typeof event !== 'object' || Array.isArray(event)) throw new Error('record must be an object');
          return event;
        } catch (error) {
          throw new Error(`Invalid evidence ledger record ${index + 1}: ${error.message}`);
        }
      });
    } finally {
      fs.closeSync(fd);
    }
  }

  quarantineIncompleteTail() {
    const bytes = fs.readFileSync(this.filePath);
    if (!bytes.length || bytes[bytes.length - 1] === 0x0a) return { quarantined: false, reason: 'NO_INCOMPLETE_TAIL' };
    const lastNewline = bytes.lastIndexOf(0x0a);
    const tail = bytes.subarray(lastNewline + 1);
    const dir = path.join(path.dirname(this.filePath), 'quarantine');
    fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
    const target = path.join(dir, `ledger-tail-${process.pid}-${Date.now()}.bin`);
    const qfd = fs.openSync(target, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_EXCL | (fs.constants.O_NOFOLLOW || 0), 0o600);
    try { writeAll(qfd, tail); fs.fsyncSync(qfd); } finally { fs.closeSync(qfd); }
    const dfd = fs.openSync(dir, fs.constants.O_RDONLY);
    try { fs.fsyncSync(dfd); } finally { fs.closeSync(dfd); }
    return { quarantined: true, reference: target, bytes_preserved: tail.length, original_preserved: true };
  }

  verifyDetailed() {
    let records;
    try {
      records = this._readAll();
    } catch (error) {
      return { valid: false, count: 0, error: error.message };
    }
    let previousHash = GENESIS_HASH;
    for (let index = 0; index < records.length; index += 1) {
      const event = records[index];
      const { event_hash: suppliedHash, ...body } = event;
      if (event.sequence !== index + 1) {
        return { valid: false, count: records.length, failed_sequence: index + 1, error: 'SEQUENCE_MISMATCH' };
      }
      if (event.previous_hash !== previousHash) {
        return { valid: false, count: records.length, failed_sequence: index + 1, error: 'PREVIOUS_HASH_MISMATCH' };
      }
      if (typeof suppliedHash !== 'string' || !/^blake3-512:[0-9a-f]{128}$/.test(suppliedHash)) {
        return { valid: false, count: records.length, failed_sequence: index + 1, error: 'EVENT_HASH_FORMAT_INVALID' };
      }
      let calculated;
      try {
        calculated = canonicalHash(body);
      } catch (error) {
        return { valid: false, count: records.length, failed_sequence: index + 1, error: error.message };
      }
      if (calculated !== suppliedHash) {
        return { valid: false, count: records.length, failed_sequence: index + 1, error: 'EVENT_HASH_MISMATCH' };
      }
      previousHash = suppliedHash;
    }
    return { valid: true, count: records.length, head_hash: previousHash };
  }

  append(event) {
    if (!event || typeof event !== 'object' || Array.isArray(event) ||
        (Object.getPrototypeOf(event) !== Object.prototype && Object.getPrototypeOf(event) !== null)) {
      throw new TypeError('event must be a plain object');
    }
    for (const key of RESERVED_KEYS) {
      if (Object.prototype.hasOwnProperty.call(event, key)) {
        throw new Error(`Reserved ledger field cannot be supplied: ${key}`);
      }
    }
    const payload = normalizeJson(event);
    const lockPath = `${this.filePath}.lock`;
    let lockFd;
    try {
      lockFd = fs.openSync(lockPath, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_EXCL | (fs.constants.O_NOFOLLOW || 0), 0o600);
    } catch (error) {
      if (error.code === 'EEXIST') throw new Error('Evidence ledger is locked; refusing concurrent or stale append');
      throw error;
    }
    try {
      writeAll(lockFd, String(process.pid) + '\n');
      fs.fsyncSync(lockFd);
    } catch (error) {
      fs.closeSync(lockFd);
      lockFd = undefined;
      try { fs.unlinkSync(lockPath); } catch (_) { /* preserve the original write error */ }
      throw error;
    }

    try {
      const verified = this.verifyDetailed();
      if (!verified.valid) {
        if (verified.error.includes('incomplete trailing record')) {
          const quarantine = this.quarantineIncompleteTail();
          throw new Error(`Evidence ledger incomplete tail preserved at ${quarantine.reference || 'unavailable'}; refusing append`);
        }
        throw new Error(`Evidence ledger integrity failure: ${verified.error}`);
      }
      const previousHash = verified.count === 0 ? GENESIS_HASH : verified.head_hash;
      const candidate = {
        sequence: verified.count + 1,
        previous_hash: previousHash,
        timestamp: new Date().toISOString(),
        ...payload,
      };
      const eventHash = canonicalHash(candidate);
      const record = { ...candidate, event_hash: eventHash };
      const line = `${JSON.stringify(record)}\n`;
      if (Buffer.byteLength(line, 'utf8') > MAX_EVENT_BYTES) throw new Error('Evidence record exceeds maximum size');
      const fd = safeOpenLedger(this.filePath);
      try {
        writeAll(fd, line);
        fs.fsyncSync(fd);
      } finally {
        fs.closeSync(fd);
      }
      const dirFd = fs.openSync(path.dirname(this.filePath), fs.constants.O_RDONLY);
      try { fs.fsyncSync(dirFd); } finally { fs.closeSync(dirFd); }
      return record;
    } finally {
      if (lockFd !== undefined) fs.closeSync(lockFd);
      try { fs.unlinkSync(lockPath); } catch (error) {
        if (error.code !== 'ENOENT') throw error;
      }
    }
  }

  recent(limit = 50) {
    if (!Number.isInteger(limit) || limit < 0 || limit > 10000) {
      throw new RangeError('limit must be an integer between 0 and 10000');
    }
    const verification = this.verifyDetailed();
    if (!verification.valid) throw new Error(`Evidence ledger integrity failure: ${verification.error}`);
    return limit === 0 ? [] : this._readAll().slice(-limit).reverse();
  }

  verifyChain() {
    return this.verifyDetailed().valid;
  }
}

module.exports = { EvidenceLedger, canonicalHash, canonicalJSON };
