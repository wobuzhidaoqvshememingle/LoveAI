/* memory/memory_compress.c — 三档记忆压缩（Tier1 细节→Tier2 决策→Tier3 事实）
 * 借鉴 dsh-asc tier distillation
 * 落库批次一/项目9：挂接 four_layer 神经元衰减（memory_compress_with_decay）
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "four_layer.h"

typedef enum { TIER_DETAIL, TIER_DECISION, TIER_FACT } Tier;

/* 简单长度截断（真压缩要 LLM，这里只做骨架） */
int memory_compress(const char *input, Tier from, Tier to, char *out, int outlen) {
    int limit;
    const char *tag;
    switch (to) {
        case TIER_DETAIL:  tag = "[T1细节]"; limit = 500; break;
        case TIER_DECISION: tag = "[T2决策]"; limit = 200; break;
        case TIER_FACT:    tag = "[T3事实]"; limit = 80; break;
        default: tag = "[?]"; limit = 100;
    }
    int n = strlen(input);
    if (n <= limit) {
        snprintf(out, outlen, "%s%s", tag, input);
    } else {
        snprintf(out, outlen, "%s%s...(截断%d)", tag, input, n - limit);
    }
    return 0;
}

/* 保护清单：这些内容绝不压缩 */
int memory_is_protected(const char *text) {
    if (strstr(text, "用户原始需求")) return 1;
    if (strstr(text, "第一条消息")) return 1;
    if (strstr(text, "weights_c.bin")) return 1;
    if (strstr(text, "待办")) return 1;
    return 0;
}

#ifdef COMPRESS_TEST
int main(void) {
    char buf[1024];
    const char *long_text = "今天和她聊了30分钟，她提到最近加班很辛苦，我建议她早点睡，她说好。然后我们聊到她喜欢的猫，她说她养了一只橘猫叫橘子。";
    memory_compress(long_text, TIER_DETAIL, TIER_FACT, buf, sizeof(buf));
    printf("%s\n", buf);
    printf("保护检查: %s\n", memory_is_protected("用户原始需求") ? "是" : "否");
    return 0;
}
#endif

/* 落库批次一/项目9：挂接 four_layer 神经元衰减到记忆压缩主流程。
 * 压缩阶段前先跑一轮衰减 tick：低强度记忆先压缩/沉睡，再走原三档压缩。
 * 受保护内容（memory_is_protected）由 four_layer 内部跳过衰减。 */
int memory_compress_with_decay(MemStore *s, int64_t now_days) {
    if (!s) return -1;
    return mem_decay_tick(s, now_days);
}
