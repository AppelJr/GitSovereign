# Sovereignty IOMMU Descriptor and Event Ledger Contract v0.3

Status: IMPLEMENTATION IN PROGRESS. SOFTWARE GATE ONLY. HARDWARE IOMMU ACCEPTANCE NOT ESTABLISHED.

This revision supersedes v0.1/v0.2 where they conflict. A software adapter is not an IOMMU, hardware isolation proof, PQC signer, or tamper-resistant storage device.

## Descriptor contract
The C11 ABI is compiled from hardware/include/sovereign_dma_descriptor.h and statically asserts a 112-byte size and critical field offsets. The logical descriptor contains version, size (112 bytes for the current field layout), opaque descriptor/transaction IDs, source/destination IOVAs, transfer length, source/destination domains, operation, permissions, crypto mode, tag length, metadata/completion IOVAs, policy epoch, nonce reference, flags and reserved field. No key or key-derivation material may appear in it.

Integers are exact unsigned values. Unsupported version/size, unknown/missing fields, out-of-range values, nonzero reserved bits, zero/oversized transfer, IOVA overflow, unauthorized domains, excess permissions, invalid mappings, failed crypto/tag authorization, stale epoch and replay are rejected before execution. The hardware adapter remains the actual enforcement boundary.

## Rejection and quarantine
Capture submitted descriptor bytes into protected quarantine before invalidating/scrubbing the execution slot. Then append the rejection receipt. Never zero the only evidence copy before digesting/preserving it. If capture, slot invalidation/scrub, or evidence append fails, the DMA domain must remain halted and fault latch asserted. Quarantine capacity/overflow and replay persistence across reset require hardware-backed implementation; the reference gate's in-memory replay set is not production replay protection.

Receipts remain PENDING_SIGNATURE until sealed by real signatures. Never mark SEALED without signature and independent verification.

## Ledger requirements
The ledger uses real BLAKE3-512 and a sequential previous-hash chain. The current writer uses an atomic O_CREAT|O_EXCL lock file (kernel-serialized interprocess exclusion); stale locks fail closed and require operator recovery. This is not a native advisory flock implementation. Required controls: exclusive interprocess append serialization; re-read/verify head while locked; complete-write loop; file fsync then directory fsync; strict JSON rejecting duplicate keys, malformed data, non-finite numbers and trailing bytes; bounded record size; verify before tail reads; quarantine/preserve incomplete records without silently trusting or truncating them. A hash chain alone is not a signature and does not stop full rewrite by a privileged attacker.

## Signatures and external checkpoints
Production seal requires ML-DSA-87 (FIPS 204) primary plus Ed25519 companion signatures over the same canonical event bytes, digest, sequence, previous hash, schema/profile and key IDs. Verify enrollment, algorithm, signatures, revocation and policy epoch. Missing keys/provider/verifier is a hard denial; no unapproved fallback.

External checkpoint must independently publish and verify sequence, head digest, time and signer identity in a separately controlled trust domain. Local copies are not external checkpoints. Until real enrolled keys, custody, revocation, provider binaries and independent verifier are installed and exercised, signing is NOT_IMPLEMENTED and checkpointing is NOT_ESTABLISHED.

## Hardware acceptance evidence
Target-board tests are required for IOMMU enablement/domain isolation, unauthorized DMA rejection, protected plaintext destination, IOVA boundaries, atomic denial/no partial transfer, invalid AEAD tag rejection, fault-latch persistence, quarantine isolation, reset survival and DMA rail-loss survival. These remain NOT_RUN until executed on target hardware with captured configuration and independent evidence.

## Event categories
IDENTITY_ESTABLISHED; AUTHORIZATION_GRANTED/DENIED; CERTIFICATE_ISSUED/REVOKED; JWT_VERIFIED; DMA_DESCRIPTOR_DECISION; DMA_DESCRIPTOR_REJECTED; DESCRIPTOR_SEALED/ZEROIZED; KEY_ROTATED; POLICY_EPOCH_CHANGED; EVIDENCE_VERIFICATION_FAILED.

## Status vocabulary
PASS means executed and independently verified. FAIL means executed and failed. NOT_RUN means not executed. BLOCKED means a required dependency/authority/hardware is unavailable. UNPROVEN means evidence is insufficient. PENDING_SIGNATURE means captured/chained but not sealed. CHECKPOINT_PENDING means no verified external checkpoint exists. Software tests cannot promote hardware controls to PASS.


## Verified implementation status at v0.3
| Control | Status | Evidence boundary |
|---|---|---|
| Real BLAKE3-512 hash chain | PASS | CI known vector and ledger verification |
| Strict duplicate-key JSON parser | PASS | CI parser tests |
| Complete-write loop | PASS | CI ledger tests |
| File and directory fsync | PASS | Code path executed by ledger tests |
| Interprocess exclusion | PASS | Atomic exclusive lock-file test; not native flock |
| Automatic incomplete-tail quarantine on append | PASS | Recovery test; original remains unchanged |
| Native advisory flock | NOT_IMPLEMENTED | Requires platform lock adapter |
| ML-DSA-87 primary signature | NOT_IMPLEMENTED | No enrolled private key/provider configured in this repo |
| Ed25519 companion signature | NOT_IMPLEMENTED | No enrolled companion key/provider configured in this repo |
| Independent signature verification | NOT_IMPLEMENTED | No production key registry/provider configured |
| External checkpoint service/outbox | NOT_IMPLEMENTED | No independently administered provider configured |
| Hardware IOMMU enforcement | NOT_RUN | Software gate only; target hardware required |
| DMA fault latch / rail-loss durability | NOT_RUN | Target-board power/reset tests required |
