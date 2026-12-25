#ifndef SOVEREIGN_DMA_DESCRIPTOR_H
#define SOVEREIGN_DMA_DESCRIPTOR_H

#include <stddef.h>
#include <stdint.h>

#define SOVEREIGN_DMA_DESCRIPTOR_V1 1u
#define SOVEREIGN_DMA_DESCRIPTOR_V1_SIZE 112u

typedef struct SovereignDmaDescriptor {
    uint32_t version;
    uint32_t descriptor_size;

    uint64_t descriptor_id;
    uint64_t transaction_id;

    uint64_t source_iova;
    uint64_t destination_iova;
    uint64_t transfer_length;

    uint32_t source_domain;
    uint32_t destination_domain;

    uint32_t operation;
    uint32_t permissions;

    uint32_t crypto_mode;
    uint32_t tag_length;

    uint64_t metadata_iova;
    uint64_t completion_iova;

    uint64_t policy_epoch;
    uint64_t nonce_reference;

    uint32_t flags;
    uint32_t reserved;
} SovereignDmaDescriptor;

#if defined(__STDC_VERSION__) && __STDC_VERSION__ >= 201112L
_Static_assert(sizeof(SovereignDmaDescriptor) == SOVEREIGN_DMA_DESCRIPTOR_V1_SIZE,
               "Sovereign DMA descriptor v1 ABI size mismatch");
_Static_assert(offsetof(SovereignDmaDescriptor, descriptor_id) == 8u, "descriptor_id offset");
_Static_assert(offsetof(SovereignDmaDescriptor, source_iova) == 24u, "source_iova offset");
_Static_assert(offsetof(SovereignDmaDescriptor, source_domain) == 48u, "source_domain offset");
_Static_assert(offsetof(SovereignDmaDescriptor, metadata_iova) == 72u, "metadata_iova offset");
_Static_assert(offsetof(SovereignDmaDescriptor, policy_epoch) == 88u, "policy_epoch offset");
_Static_assert(offsetof(SovereignDmaDescriptor, flags) == 104u, "flags offset");
#endif

#endif
