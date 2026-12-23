'use strict';
const { canonicalHash, canonicalJSON } = require('../evidence/ledger');
const FIELDS = ['version','descriptor_size','descriptor_id','transaction_id','source_iova','destination_iova','transfer_length','source_domain','destination_domain','operation','permissions','crypto_mode','tag_length','metadata_iova','completion_iova','policy_epoch','nonce_reference','flags','reserved'];
const U32 = new Set(['version','descriptor_size','source_domain','destination_domain','operation','permissions','crypto_mode','tag_length','flags','reserved']);
const U64 = new Set(['descriptor_id','transaction_id','source_iova','destination_iova','transfer_length','metadata_iova','completion_iova','policy_epoch','nonce_reference']);
const MAX64 = (1n << 64n) - 1n;
function uint(v, field, max) {
  let n;
  try { if (typeof v === 'bigint') n=v; else if (typeof v === 'number' && Number.isSafeInteger(v)) n=BigInt(v); else if (typeof v === 'string' && /^(0|[1-9][0-9]*)$/.test(v)) n=BigInt(v); else throw Error(); } catch (_) { throw new TypeError(field + ' must be an exact unsigned integer'); }
  if (n < 0n || n > max) throw new RangeError(field + ' out of range');
  return n.toString();
}
function normalizeDescriptor(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new TypeError('descriptor must be an object');
  for (const k of Object.keys(input)) if (!FIELDS.includes(k)) throw new TypeError('unknown descriptor field: ' + k);
  const out = Object.create(null);
  for (const k of FIELDS) {
    if (!Object.prototype.hasOwnProperty.call(input,k)) throw new TypeError('missing descriptor field: ' + k);
    out[k] = U32.has(k) ? uint(input[k],k,0xffffffffn) : uint(input[k],k,MAX64);
  }
  if (out.reserved !== '0') throw Object.assign(new Error('RESERVED_FIELD_NONZERO'),{code:'RESERVED_FIELD_NONZERO'});
  return out;
}
class DmaDescriptorGate {
  constructor(o) {
    if (!o || !Number.isInteger(o.descriptorSize) || !Number.isSafeInteger(o.maxTransferLength) || o.maxTransferLength < 1 || !Number.isSafeInteger(o.policyEpoch) || o.policyEpoch < 0) throw new TypeError('descriptor size, transfer limit and policy epoch required');
    if (!o.domains || !o.operations || !o.scar || typeof o.scar.append !== 'function' || !o.quarantine || typeof o.quarantine.preserve !== 'function' || !o.hardware || typeof o.hardware.execute !== 'function' || typeof o.hardware.invalidateAndScrub !== 'function' || typeof o.hardware.validateMappings !== 'function') throw new TypeError('domain, operation, SCAR, quarantine and hardware adapters required');
    this.version=o.version||1; this.descriptorSize=o.descriptorSize; this.max=BigInt(o.maxTransferLength); this.epoch=BigInt(o.policyEpoch);
    this.domains=o.domains; this.operations=o.operations; this.scar=o.scar; this.quarantine=o.quarantine; this.hardware=o.hardware; this.seen=new Set();
  }
  validate(raw) {
    const d=normalizeDescriptor(raw);
    if (Number(d.version)!==this.version || Number(d.descriptor_size)!==this.descriptorSize) throw Object.assign(new Error('DESCRIPTOR_VERSION_OR_SIZE_UNSUPPORTED'),{code:'DESCRIPTOR_VERSION_OR_SIZE_UNSUPPORTED'});
    if (this.seen.has(d.descriptor_id)) throw Object.assign(new Error('DESCRIPTOR_REPLAY'),{code:'DESCRIPTOR_REPLAY'});
    const src=this.domains[d.source_domain], dst=this.domains[d.destination_domain], op=this.operations[d.operation];
    if (!src || !dst || !op) throw Object.assign(new Error('DOMAIN_OR_OPERATION_UNAUTHORIZED'),{code:'DOMAIN_OR_OPERATION_UNAUTHORIZED'});
    const p=Number(d.permissions);
    if ((p & ~Number(op.permissionMask))!==0 || (p & ~Number(src.permissionMask))!==0 || (p & ~Number(dst.permissionMask))!==0) throw Object.assign(new Error('PERMISSION_EXCEEDED'),{code:'PERMISSION_EXCEEDED'});
    const len=BigInt(d.transfer_length), s=BigInt(d.source_iova), t=BigInt(d.destination_iova);
    if (len===0n || len>this.max || s+len>MAX64 || t+len>MAX64) throw Object.assign(new Error('IOVA_RANGE_OR_LENGTH_INVALID'),{code:'IOVA_RANGE_OR_LENGTH_INVALID'});
    if (BigInt(d.policy_epoch)!==this.epoch) throw Object.assign(new Error('POLICY_EPOCH_STALE'),{code:'POLICY_EPOCH_STALE'});
    if (this.hardware.validateMappings({descriptor:d,source:src,destination:dst})!==true) throw Object.assign(new Error('IOVA_MAPPING_INVALID'),{code:'IOVA_MAPPING_INVALID'});
    if (this.hardware.validateCrypto({descriptor:d})!==true) throw Object.assign(new Error('CRYPTO_AUTHORIZATION_OR_TAG_INVALID'),{code:'CRYPTO_AUTHORIZATION_OR_TAG_INVALID'});
    return d;
  }
  async submit(raw, rawBytes) {
    let d;
    try {
      d=this.validate(raw);
      this.seen.add(d.descriptor_id);
      await this.scar.append({event:'DMA_DESCRIPTOR_DECISION',decision:'ALLOW',phase:'PRE_EXECUTION',descriptor_id:d.descriptor_id,transaction_id:d.transaction_id,source_domain:d.source_domain,destination_domain:d.destination_domain,operation:d.operation,policy_epoch:d.policy_epoch,descriptor_digest:canonicalHash(d),reason_code:'AUTHORIZED'});
      const result=await this.hardware.execute(d);
      if (!result || result.completed!==true) throw Object.assign(new Error('DMA_COMPLETION_INVALID'),{code:'DMA_COMPLETION_INVALID'});
      await this.scar.append({event:'DMA_DESCRIPTOR_COMPLETED',decision:'COMPLETE',descriptor_id:d.descriptor_id,transaction_id:d.transaction_id,descriptor_digest:canonicalHash(d),policy_epoch:d.policy_epoch,completion_status:'VERIFIED'});
      return {decision:'ALLOW',descriptor_digest:canonicalHash(d),result};
    } catch (error) {
      const reason=error.code||'DESCRIPTOR_INVALID'; let ref=null, captured=false, scrubbed=false;
      try { ref=await this.quarantine.preserve({rawBytes:Buffer.isBuffer(rawBytes)?Buffer.from(rawBytes):Buffer.from(canonicalJSON(raw)),descriptorId:d?d.descriptor_id:String(raw&&raw.descriptor_id||'unknown'),reason,policyEpoch:d?d.policy_epoch:String(raw&&raw.policy_epoch||'unknown')}); captured=true; } catch (_) {}
      try { await this.hardware.invalidateAndScrub(); scrubbed=true; } catch (_) {}
      try {
        await this.scar.append({event:'DMA_DESCRIPTOR_REJECTED',descriptor_id:d?d.descriptor_id:String(raw&&raw.descriptor_id||'unknown'),transaction_id:d?d.transaction_id:String(raw&&raw.transaction_id||'unknown'),descriptor_digest:d?canonicalHash({descriptor:d,descriptor_id:d.descriptor_id,transaction_id:d.transaction_id,rejection_reason:reason,policy_epoch:d.policy_epoch}):canonicalHash({raw_bytes_hex:Buffer.from(rawBytes||'').toString('hex'),rejection_reason:reason}),capture_status:captured?'PRESERVED':'FAILED',execution_slot_status:scrubbed?'INVALIDATED':'INVALIDATION_FAILED',slot_scrub_status:scrubbed?'COMPLETE':'FAILED',rejection_reason:reason,policy_epoch:d?d.policy_epoch:String(raw&&raw.policy_epoch||'unknown'),quarantine_reference:ref,evidence_status:captured&&scrubbed?'PENDING_SIGNATURE':'FAILED'});
      } catch (_) { throw Object.assign(new Error('EVIDENCE_FAILURE_DMA_DOMAIN_MUST_REMAIN_HALTED'),{code:'EVIDENCE_FAILURE_DMA_DOMAIN_MUST_REMAIN_HALTED',cause:error}); }
      if (!captured || !scrubbed) throw Object.assign(new Error('REJECTION_CONTAINMENT_INCOMPLETE_DMA_DOMAIN_MUST_REMAIN_HALTED'),{code:'REJECTION_CONTAINMENT_INCOMPLETE_DMA_DOMAIN_MUST_REMAIN_HALTED',cause:error});
      throw error;
    }
  }
}
module.exports={DmaDescriptorGate,normalizeDescriptor};
