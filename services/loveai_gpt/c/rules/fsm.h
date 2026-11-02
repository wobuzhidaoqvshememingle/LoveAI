// fsm.h - FSM 骨架 + 8 意图分类 + 槽位抽取（规则 1/2）
#ifndef LOVEAI_RULES_FSM_H
#define LOVEAI_RULES_FSM_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 对用户文本做意图分类，结果写入 s->current_intent
// 返回识别到的 Intent
uint8_t fsm_classify_intent(LoveAIState *s, const char *text);

// 槽位抽取：时间/人名/数字，写入 s->slot_time/person/number
void fsm_extract_slots(LoveAIState *s, const char *text);

// 一站式：分类 + 抽槽
void fsm_update(LoveAIState *s, const char *text);

#ifdef __cplusplus
}
#endif

#endif
