/* attachment_cli.c - 好感度六段 CLI（深化A 联测真实 C 调用点）
 * 编译：gcc -O2 -std=gnu11 -Wall -I rules -o attachment_cli.exe attachment_cli.c attachment.c state.c
 * 用法：attachment_cli.exe <初始分数> <增量>  → 输出更新后分数与六段等级
 */
#include "attachment.h"
#include <stdio.h>
#include <stdlib.h>

static const char *stage_name(int st) {
    switch (st) {
    case AFF_STRANGER:  return "陌生";
    case AFF_FAMILIAR:  return "眼熟";
    case AFF_ACQUAINT:  return "熟人";
    case AFF_CLOSE:     return "亲近";
    case AFF_SOULMATE:  return "挚友";
    case AFF_INTIMATE:  return "密友";
    default:            return "?";
    }
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: attachment_cli.exe <init_score> <delta>\n");
        return 2;
    }
    int init = atoi(argv[1]);
    int delta = atoi(argv[2]);
    LoveAIState s;
    state_init(&s);
    s.affection_score = (int16_t)(init < 0 ? 0 : (init > 1000 ? 1000 : init));
    int score = affection_update(&s, delta);
    int st = affection_stage(score);
    printf("score:  %d\n", score);
    printf("stage:  %s\n", stage_name(st));
    printf("talk_prob: %.2f\n", affection_talk_prob(score));
    printf("tmpl_weight: %.2f\n", affection_template_weight(score));
    return 0;
}
