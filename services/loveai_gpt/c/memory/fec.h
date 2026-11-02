// fec.h - 简化汉明码纠删
#ifndef LOVEAI_FEC_H
#define LOVEAI_FEC_H
#ifdef __cplusplus
extern "C" {
#endif
// 简化：每 8 字节数据加 2 字节校验和
typedef struct { unsigned char data[8]; unsigned char cksum[2]; } FECBlock;
FECBlock fec_encode(const unsigned char *data);
int fec_decode(FECBlock *blk);  // 返回 0=正确，1=已纠正，-1=不可纠
#ifdef __cplusplus
}
#endif
#endif
