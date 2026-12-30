#include "sovereign_dma_descriptor.h"

int main(void) {
    SovereignDmaDescriptor descriptor = {0};
    descriptor.version = SOVEREIGN_DMA_DESCRIPTOR_V1;
    descriptor.descriptor_size = SOVEREIGN_DMA_DESCRIPTOR_V1_SIZE;
    return (int)(sizeof(descriptor) != descriptor.descriptor_size);
}
