'use strict';
const test=require('node:test'), assert=require('node:assert/strict'), fs=require('node:fs'), os=require('node:os'), path=require('node:path');
const {EvidenceLedger}=require('../backend/evidence/ledger');
test('quarantines and preserves incomplete tail without modifying original ledger',t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'scar-tail-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const file=path.join(dir,'events.jsonl');const ledger=new EvidenceLedger(file);
 ledger.append({event:'one'});fs.appendFileSync(file,'{"partial"');
 const before=fs.readFileSync(file);const result=ledger.quarantineIncompleteTail();
 assert.equal(result.quarantined,true);assert.equal(result.original_preserved,true);
 assert.deepEqual(fs.readFileSync(file),before);assert.equal(fs.readFileSync(result.reference).toString(),'{"partial"');
 assert.equal(ledger.verifyDetailed().valid,false);
});

test('append automatically preserves incomplete tail then refuses to continue',t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'scar-tail-append-'));t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const file=path.join(dir,'events.jsonl');const ledger=new EvidenceLedger(file);
 ledger.append({event:'one'});fs.appendFileSync(file,'{"unfinished"');
 assert.throws(()=>ledger.append({event:'two'}),/incomplete tail preserved/);
 const qdir=path.join(dir,'quarantine');
 assert.equal(fs.readdirSync(qdir).length,1);
 assert.equal(fs.readFileSync(file,'utf8').endsWith('{"unfinished"'),true);
});
