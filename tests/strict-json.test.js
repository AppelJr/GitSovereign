'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {parseStrictJSON}=require('../backend/evidence/strict-json');
test('parses nested JSON',()=>assert.deepEqual(parseStrictJSON('{"a":[1,true,null,{"b":"x"}]}').a,[1,true,null,{b:'x'}]));
test('rejects duplicate keys at every depth',()=>{assert.throws(()=>parseStrictJSON('{"a":1,"a":2}'),/Duplicate/);assert.throws(()=>parseStrictJSON('{"a":{"b":1,"b":2}}'),/Duplicate/);});
test('rejects nonfinite and trailing data',()=>{assert.throws(()=>parseStrictJSON('1e999'),/Non-finite/);assert.throws(()=>parseStrictJSON('{"a":1} x'),/Trailing/);});
