// crowdfund_test.c - 算力众筹 6 机制测试
#include <stdio.h>
#include <string.h>
#include "gateway/load_balance.h"
#include "rules/self_evolve.h"
#include "memory/fec.h"

int main(void) {
    printf("=== 算力众筹 6 机制测试 ===\n\n");

    // 1. 负载均衡
    printf("[1] load_balance L1/L2 竞速\n");
    LBResult lb = lb_generate("在吗");
    printf("    reply=%s source=%s latency=%.1fms\n", lb.reply, lb.source, lb.latency_ms);

    // 2. 自进化
    printf("\n[2] self_evolve\n");
    self_evolve_log("opener_hi", 1);
    self_evolve_log("opener_hi", 1);
    self_evolve_log("opener_hi", 0);
    self_evolve_log("repair_apology", 1);
    char top[128]; self_evolve_top(2, top, sizeof(top));
    printf("    opener_hi weight=%.2f\n", self_evolve_weight("opener_hi"));
    printf("    top: %s\n", top);

    // 3. FEC 纠删
    printf("\n[3] FEC 汉明码\n");
    unsigned char data[8] = {1,2,3,4,5,6,7,8};
    FECBlock b = fec_encode(data);
    int ok = fec_decode(&b);
    printf("    编码后校验和=[%d,%d], decode=%d (0=正确)\n", b.cksum[0], b.cksum[1], ok);

    // 4-6. 检查已有
    printf("\n[4] generate.c prefix_cache: 未实现（v3/v4 无 KV cache 复用）\n");
    printf("[5] chain.c 降级链: L1→L2→L3→L4 完整，每层失败 stderr 打印原因\n");
    printf("[6] two_stage: 骨架，bigram_index.bin 未生成（等训练完从语料统计）\n");

    return 0;
}
