// rules_test.c - P0 21 条规则自测
// 编译: gcc -O2 -o rules_test.exe rules_test.c state.c fsm.c emotion.c attachment.c
//       tom.c oxytocin.c escalate.c cwnd.c gottman.c repair.c closing.c misc.c
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "state.h"
#include "fsm.h"
#include "emotion.h"
#include "attachment.h"
#include "tom.h"
#include "oxytocin.h"
#include "escalate.h"
#include "cwnd.h"
#include "gottman.h"
#include "repair.h"
#include "closing.h"
#include "misc.h"

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

int main(void) {
    LoveAIState s;
    char buf[128];

    printf("=== P0 规则自测 ===\n\n");

    // ---- 规则 1/2：FSM + 意图 + 槽位 ----
    printf("[规则1/2] FSM 意图分类+槽位\n");
    state_init(&s);
    fsm_update(&s, "我今天累死了");
    CHECK(s.current_intent == INTENT_COMFORT, "识别 comfort 意图");
    fsm_update(&s, "明天晚上八点和张三吃饭");
    CHECK(s.current_intent == INTENT_PLAN, "识别 plan 意图");
    CHECK(strstr(s.slot_time, "明天") != NULL && strstr(s.slot_time, "晚上") != NULL,
          "抽出时间槽 明天晚上");
    CHECK(strstr(s.slot_person, "张") != NULL, "抽出人名槽");

    // ---- 规则 3：oxytocin 门控 ----
    printf("\n[规则3] oxytocin 绑定门控\n");
    state_init(&s);
    CHECK(oxytocin_allow_flirt(&s) == 0, "新用户 oxytocin=10 禁调情");
    CHECK(oxytocin_allow_nickname(&s) == 0, "新用户禁专属昵称");
    s.oxytocin_level = 70;
    CHECK(oxytocin_allow_flirt(&s) == 1, "oxytocin=70 允许调情");
    CHECK(oxytocin_allow_nickname(&s) == 1, "oxytocin=70 解锁昵称");

    // ---- 规则 4：attachment ----
    printf("\n[规则4] 依恋类型推断+回复约束\n");
    state_init(&s);
    // 模拟焦虑型输入
    attachment_update(&s, "你是不是不爱我了");
    attachment_update(&s, "你是不是烦我了");
    attachment_update(&s, "你是不是不爱我了");
    attachment_infer(&s);
    CHECK(s.attachment_style == ATTACH_ANXIOUS, "推断为焦虑型");
    CHECK(attachment_check_reply(&s, "你想多了") == 0, "焦虑型拦截'你想多了'");
    CHECK(attachment_check_reply(&s, "我在的，怎么了") == 1, "焦虑型允许正常回复");
    // 回避型
    state_init(&s);
    attachment_update(&s, "别管我");
    attachment_update(&s, "我想静静");
    attachment_infer(&s);
    CHECK(s.attachment_style == ATTACH_AVOIDANT, "推断为回避型");
    CHECK(attachment_check_reply(&s, "这是一段很长很长的回复，超过四十个字了，回避型用户会觉得有压力，我们来测试一下长度限制是不是生效了") == 0,
          "回避型拦截长回复");

    // ---- 规则 5：tom_slot "没事"改写 ----
    printf("\n[规则5] ToM 三槽 + '没事'改写\n");
    state_init(&s);
    s.turn_count = 5;
    // 先制造负面
    tom_update(&s, "气死我了");
    tom_update(&s, "你根本不懂");
    tom_update(&s, "算了");
    // 现在用户说"没事"
    int rewrote = tom_rewrite_when_fine(&s, "没事");
    CHECK(rewrote == 1, "'没事'+近3轮负面 → 触发改写");
    CHECK(s.current_intent == INTENT_REASSURE, "改写为 INTENT_REASSURE");
    CHECK(s.tom_belief == TOM_BELIEF_UPSET, "belief=UPSET");

    // ---- 规则 6/7/8：情绪管线 ----
    printf("\n[规则6/7/8] 情绪标签/强度/Gross阶段\n");
    state_init(&s);
    emotion_update(&s, "气死我了！！！");
    CHECK(s.emotion_label == EMO_ANGER, "识别生气");
    CHECK(s.emotion_intensity >= 7, "高强度>=7");
    CHECK(s.emotion_stage == ESTAGE_PEAK, "进入 PEAK 阶段");
    emotion_name_template(&s, buf, sizeof(buf));
    CHECK(strstr(buf, "生气") != NULL, "命名模板含'生气'");
    CHECK(emotion_advice_allowed(&s) == 0, "PEAK 阶段禁止建议");
    CHECK(emotion_reply_length_cap(&s) >= 40, "高强度允许长回复接住");

    // ---- 规则 9：need_starving ----
    printf("\n[规则9] 三需求诊断\n");
    state_init(&s);
    need_starving_update(&s, "我妈非要我考公");
    CHECK(s.need_starving & 1, "诊断自主需求(autonomy)");

    // ---- 规则 10：novelty ----
    printf("\n[规则10] 惊喜度预算\n");
    state_init(&s);
    novelty_update(&s, "哦");
    novelty_update(&s, "嗯");
    novelty_update(&s, "哦");
    CHECK(s.novelty_budget < 60, "连续短回复降低 budget");

    // ---- 规则 11：escalate 断路器 ----
    printf("\n[规则11] 吵架断路器\n");
    state_init(&s);
    escalate_update(&s, "？？你根本不懂");
    escalate_update(&s, "你总是这样");
    escalate_update(&s, "你从来都不关心我");
    CHECK(escalate_breaker_tripped(&s) == 1, "3次高分后断路器触发");

    // ---- 规则 12：cwnd ----
    printf("\n[规则12] TCP 慢启动\n");
    state_init(&s);
    CHECK(s.cwnd == 2, "新用户 cwnd=2 短句");
    CHECK(cwnd_reply_cap(&s) <= 30, "cwnd=2 回复短");

    // ---- 规则 13：reciprocity ----
    printf("\n[规则13] 互惠四态\n");
    state_init(&s);
    reciprocity_update(&s, "哦");
    CHECK(s.reciprocity == RECIP_COLD, "短回复识别为冷");

    // ---- 规则 14：relationship_mode ----
    printf("\n[规则14] 关系模式撩人权重\n");
    state_init(&s);
    CHECK(relationship_flirt_weight(&s) == 0.3f, "长期模式撩人权重×0.3");

    // ---- 规则 15：face_threat ----
    printf("\n[规则15] 面子威胁\n");
    state_init(&s);
    s.attachment_style = ATTACH_ANXIOUS;
    CHECK(face_threat_check(&s, "你错了") == 0, "焦虑型拦截否定");

    // ---- 规则 16：test_detector ----
    printf("\n[规则16] 测试行为识别\n");
    state_init(&s);
    CHECK(test_detector_update(&s, "我这种人谁会喜欢") == 1, "识别测试行为");

    // ---- 规则 17：gottman 四骑士 ----
    printf("\n[规则17] Gottman 四骑士硬约束\n");
    CHECK(gottman_check_reply(&s, "你总是这样") == 0, "拦截'你总是'");
    CHECK(gottman_check_reply(&s, "你从来都不关心我") == 0, "拦截'你从来'");
    CHECK(gottman_check_reply(&s, "我理解你的感受") == 1, "允许正常回复");

    // ---- 规则 18：emotional_bank ----
    printf("\n[规则18] 情感账户\n");
    state_init(&s);
    emotional_bank_update(&s, "我记得你上次说过");
    CHECK(s.emotional_bank > 0, "记忆调用存款 +");

    // ---- 规则 19：repair_signal ----
    printf("\n[规则19] 台阶检测\n");
    state_init(&s);
    s.escalate_cnt = 3;
    CHECK(repair_detect(&s, "你吃了吗") == 1, "吵架后'你吃了吗'识别为台阶");
    CHECK(s.emotional_bank >= 5, "台阶接住 bank+=5");

    // ---- 规则 20：closing ----
    printf("\n[规则20] 结尾器 + 首次会话保护\n");
    state_init(&s);
    s.turn_count = 1;
    CHECK(closing_allow_flirt_early(&s) == 0, "首次会话前3轮禁调情");
    int closed = closing_detect(&s, "我睡了", buf, sizeof(buf));
    CHECK(closed == 1, "检测'睡了'触发结尾");
    CHECK(strstr(buf, "等你回来") != NULL, "结尾语含'等你回来'");

    // ---- 规则 21：幂等去重 ----
    printf("\n[规则21] 幂等去重\n");
    state_init(&s);
    state_on_ai_reply(&s, "我在的呀", 1000);
    CHECK(dedup_is_duplicate(&s, "我在的呀") == 1, "重复回复被识别");
    CHECK(dedup_is_duplicate(&s, "今天天气不错") == 0, "新回复不重复");

    // ---- state 大小 ----
    printf("\n[收尾] LoveAIState 字节数: %zu bytes (目标 <2048)\n", sizeof(LoveAIState));
    CHECK(sizeof(LoveAIState) < 2048, "状态结构 <2KB");

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
