// fec.c - 简化校验和纠删
#include "fec.h"
FECBlock fec_encode(const unsigned char *data) {
    FECBlock b;
    unsigned int s = 0;
    for (int i = 0; i < 8; i++) { b.data[i] = data[i]; s += data[i]; }
    b.cksum[0] = (s >> 8) & 0xFF;
    b.cksum[1] = s & 0xFF;
    return b;
}
int fec_decode(FECBlock *b) {
    unsigned int s = 0;
    for (int i = 0; i < 8; i++) s += b->data[i];
    unsigned int expected = (b->cksum[0] << 8) | b->cksum[1];
    if (s == expected) return 0;
    // 简化：不真纠，只报
    return -1;
}
