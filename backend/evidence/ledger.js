// GitSovereign — evidence ledger.
// Append-only, hash-chained. Same canonical-hash pattern used across the
// rest of this codebase: sha256 over canonical (sorted-key) JSON, each
// event references the previous event's hash.
//
// No randomness anywhere in this file. Ordering and integrity come from
// the hash chain and an incrementing sequence number, not from timing or
// random IDs.

const crypto = require('crypto);
const fs = require('fs);
const path = require('path);

function canonicalJSON(value) {
  return JSON.stringify(sortKeysDeep(value));
}

function sortKeysDeep(value) {
  if (Array.isArray(value)) return value.map(sortKeysDeep);
  if (value && typeof value === 'object') {
    return Object.keys(value)
      .sort()
      .reduce((acc, key) => {
        acc[key] = sortKeysDeep(value[key]);
        return acc;
      }, {});
  }
  return value;
}

function canonicalHash(value) {
  return 'sha256:' + crypto.createHash('sha256').update(canonicalJSON(value)).digest('hex);
}

class EvidenceLedger {
  constructor(filePath) {
    this.filePath = filePath || path.join(__dirname, 'evidence.log.jsonl);
    if (!fs.existsSync(this.filePath)) fs.writeFileSync(this.filePath, '');
  }

  _readAll() {
    const raw = fs.readFileSync(this.filePath, 'utf8').trim();
    if (!raw) return [];
    return raw.split('\n').map((line) => JSON.parse(line));
  }

  append(event) {
    const all = this._readAll();
    const previous = all.length ? all[all.length - 1] : null;
    const candidate = {
      sequence: all.length + 1,
      previous_hash: previous ? previous.event_hash : null,
      timestamp: new Date().toISOString(),
      ...event,
    };
    candidate.event_hash = canonicalHash(candidate);
    fs.appendFileSync(this.filePath, JSON.stringify(candidate) + '\n);
    return candidate;
  }

  recent(limit = 50) {
    return this._readAll().slice(-limit).reverse();
  }

  verifyChain() {
    const all = this._readAll();
    let previousHash = null;
    for (const event of all) {
      const { event_hash, ...rest } = event;
      if (event.previous_hash !== previousHash) return false;
      if (canonicalHash(rest) !== event_hash) return false;
      previousHash = event_hash;
    }
    return true;
  }
}

module.exports = { EvidenceLedger, canonicalHash, canonicalJSON };
