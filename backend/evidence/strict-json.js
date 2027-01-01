'use strict';
function parseStrictJSON(source) {
  if (typeof source !== 'string') throw new TypeError('JSON source must be a string');
  let i = 0;
  const fail = (m) => { throw new SyntaxError(m + ' at offset ' + i); };
  const ws = () => { while (i < source.length && /[\u0009\u000a\u000d\u0020]/.test(source[i])) i++; };
  function str() {
    const start = i++;
    while (i < source.length) {
      const c = source[i++];
      if (c === '"') { try { return JSON.parse(source.slice(start, i)); } catch (_) { fail('Invalid string'); } }
      if (c === '\\') {
        if (i >= source.length) fail('Invalid escape');
        const e = source[i++];
        if (e === 'u') { if (!/^[0-9a-fA-F]{4}$/.test(source.slice(i, i + 4))) fail('Invalid unicode escape'); i += 4; }
        else if (!'"\\/bfnrt'.includes(e)) fail('Invalid escape');
      } else if (c.charCodeAt(0) < 32) fail('Control character');
    }
    fail('Unterminated string');
  }
  function val(depth) {
    if (depth > 128) fail('Maximum depth exceeded');
    ws(); const c = source[i];
    if (c === '"') return str();
    if (c === '{') {
      i++; ws(); const out = {}, keys = new Set();
      if (source[i] === '}') { i++; return out; }
      while (true) {
        ws(); if (source[i] !== '"') fail('Expected object key');
        const k = str(); if (keys.has(k)) fail('Duplicate object key: ' + k); keys.add(k);
        ws(); if (source[i++] !== ':') fail('Expected colon');
        Object.defineProperty(out, k, { value: val(depth + 1), enumerable: true, writable: true, configurable: true }); ws();
        if (source[i] === '}') { i++; return out; }
        if (source[i++] !== ',') fail('Expected comma');
      }
    }
    if (c === '[') {
      i++; ws(); const out = [];
      if (source[i] === ']') { i++; return out; }
      while (true) { out.push(val(depth + 1)); ws(); if (source[i] === ']') { i++; return out; } if (source[i++] !== ',') fail('Expected comma'); }
    }
    for (const [lit, v] of [['true',true],['false',false],['null',null]]) if (source.startsWith(lit, i)) { i += lit.length; return v; }
    const m = source.slice(i).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);
    if (!m) fail('Invalid JSON value');
    i += m[0].length; const n = Number(m[0]); if (!Number.isFinite(n)) fail('Non-finite number'); return n;
  }
  const out = val(0); ws(); if (i !== source.length) fail('Trailing JSON data'); return out;
}
module.exports = { parseStrictJSON };
