'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {DmaDescriptorGate}=require('../backend/dma/descriptor-gate');
function fixture(extra={}) {
 const calls=[];
 const gate=new DmaDescriptorGate({descriptorSize:112,maxTransferLength:4096,policyEpoch:7,domains:{'1':{permissionMask:3},'2':{permissionMask:3}},operations:{'1':{permissionMask:1}},scar:{append:async e=>calls.push(['scar',e])},quarantine:{preserve:async r=>{calls.push(['capture',r]);return 'q:1';}},hardware:{validateMappings:()=>true,validateCrypto:()=>true,execute:async()=>{calls.push(['execute']);return {completed:true};},invalidateAndScrub:async()=>calls.push(['scrub'])},...extra});
 const d={version:1,descriptor_size:112,descriptor_id:'1',transaction_id:'10',source_iova:'4096',destination_iova:'8192',transfer_length:'512',source_domain:1,destination_domain:2,operation:1,permissions:1,crypto_mode:1,tag_length:16,metadata_iova:12288,completion_iova:16384,policy_epoch:7,nonce_reference:4,flags:0,reserved:0};
 return {gate,d,calls};
}
test('allows valid descriptor and records event',async()=>{const x=fixture();assert.equal((await x.gate.submit(x.d,Buffer.from('ok'))).decision,'ALLOW');assert.ok(x.calls.some(c=>c[0]==='execute'));});
test('captures rejected bytes before scrub and never executes',async()=>{const x=fixture();x.d.reserved=1;await assert.rejects(x.gate.submit(x.d,Buffer.from('bad')),/RESERVED_FIELD_NONZERO/);const n=x.calls.map(c=>c[0]);assert.ok(!n.includes('execute'));assert.ok(n.indexOf('capture')>=0&&n.indexOf('scrub')>n.indexOf('capture'));});
test('rejects stale policy epoch',async()=>{const x=fixture();x.d.policy_epoch=6;await assert.rejects(x.gate.submit(x.d,Buffer.from('bad')),/POLICY_EPOCH_STALE/);});
test('fails closed when evidence cannot be appended',async()=>{const x=fixture({scar:{append:async()=>{throw Error('disk unavailable');}}});x.d.reserved=1;await assert.rejects(x.gate.submit(x.d,Buffer.from('bad')),/EVIDENCE_FAILURE_DMA_DOMAIN_MUST_REMAIN_HALTED/);});
