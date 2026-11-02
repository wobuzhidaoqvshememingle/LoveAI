// misc.h - 剩余 P0 规则：need_starving/novelty/reciprocity/relationship_mode/
//           face_threat/test_detector/emotional_bank/dedup（规则 9/10/13/14/15/16/18/21）
#ifndef LOVEAI_RULES_MISC_H
#define LOVEAI_RULES_MISC_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 规则 9：三需求关键词诊断 → s->need_starving
void need_starving_update(LoveAIState *s, const char *text);

// 规则 10：惊喜度预算 + 3 轮防复读
void novelty_update(LoveAIState *s, const char *user_text);
int novelty_allows_topic(const LoveAIState *s, int topic_id);

// 规则 13：互惠四态
void reciprocity_update(LoveAIState *s, const char *user_text);

// 规则 14：关系模式（长期底色，撩人权重压制 ×0.3）
float relationship_flirt_weight(const LoveAIState *s);

// 规则 15：面子威胁（对焦虑先肯定，对回避给自主权）
// 返回 1=回复得体，0=违反
int face_threat_check(const LoveAIState *s, const char *reply);

// 规则 16：测试行为识别
int test_detector_update(LoveAIState *s, const char *text);

// 规则 18：情感账户记账
void emotional_bank_update(LoveAIState *s, const char *ai_reply);

// 规则 21：幂等去重（4-gram hash 比对）
// 返回 1=回复重复，需要换一条
int dedup_is_duplicate(const LoveAIState *s, const char *reply);

#ifdef __cplusplus
}
#endif

#endif
