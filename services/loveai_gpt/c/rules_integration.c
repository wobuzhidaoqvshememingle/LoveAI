// rules_integration.c - LoveAI 竞品核心规则落库层
// 把 rules/ 下的核心心理学/对话规则模块链进主推理 exe（loveai_gpt_cli.exe）。
// 本文件只做两件事：
//   1) rules_selftest() —— 一次性调用各模块导出函数，打印自检结果，证明规则真的链进了 exe；
//   2) rules_integrated_count() —— 返回已落库模块数，被 generate.c 引用，防止链接器裁剪。
//
// 落库模块清单（来自 rules/ 竞品深挖核心机制）：
//   state         全局对话状态生命周期（state_init / state_on_user_message / state_on_ai_reply）
//   fsm           8 意图分类 + 槽位抽取（规则1/2）
//   emotion       情绪标签 + 强度 + Gross 五阶段（规则6/7/8）
//   attachment    依恋类型滑动推断 + 模板池切换（规则4）
//   gottman       Gottman 四骑士输出侧硬约束（规则17）
//   repair        吵架后台阶检测 + 温暖接住（规则19）
//   repair_channel 修复通道升级：微信吵>5轮转语音/见面
//   trust_gate    信任门控：低信任时禁反制线/禁邀约

#include <stdio.h>
#include <string.h>

#include "state.h"
#include "fsm.h"
#include "emotion.h"
#include "attachment.h"
#include "gottman.h"
#include "repair.h"
#include "trust_gate.h"

// repair_channel.c 无独立头文件，这里显式声明其导出函数
void repair_reset(void);
void repair_turn(void);
int  repair_should_upgrade(void);
const char *repair_msg(void);

// 已落库模块数（供主流程读取/链接器保活）
int rules_integrated_count(void) {
    return 8;  // state, fsm, emotion, attachment, gottman, repair, repair_channel, trust_gate
}

static const char *intent_name(uint8_t it) {
    switch (it) {
        case INTENT_COMFORT:  return "COMFORT(求安慰)";
        case INTENT_PLAN:     return "PLAN(约计划)";
        case INTENT_CHAT:     return "CHAT(闲聊)";
        case INTENT_REASSURE: return "REASSURE(求确认)";
        case INTENT_ADVICE:   return "ADVICE(求建议)";
        case INTENT_FLIRT:    return "FLIRT(调情)";
        case INTENT_CLOSING:  return "CLOSING(结束)";
        default:              return "UNKNOWN";
    }
}

static const char *emo_name(uint8_t e) {
    switch (e) {
        case EMO_ANGER:   return "ANGER";
        case EMO_SAD:     return "SAD";
        case EMO_ANXIOUS: return "ANXIOUS";
        case EMO_HAPPY:   return "HAPPY";
        case EMO_HURT:    return "HURT";
        case EMO_DISGUST: return "DISGUST";
        case EMO_SURPRISE:return "SURPRISE";
        default:          return "NEUTRAL";
    }
}

static const char *attach_name(uint8_t a) {
    switch (a) {
        case ATTACH_SECURE:   return "SECURE(安全型)";
        case ATTACH_ANXIOUS:  return "ANXIOUS(焦虑型)";
        case ATTACH_AVOIDANT: return "AVOIDANT(回避型)";
        default:              return "UNKNOWN";
    }
}

// 规则自检：构造一条典型对话流，逐模块验证输出。
void rules_selftest(void) {
    LoveAIState s;
    state_init(&s);
    printf("==== LoveAI rules integration selftest ====\n");
    printf("[0] state_init done: oxytocin=%d cwnd=%d emotional_bank=%d\n",
           s.oxytocin_level, s.cwnd, s.emotional_bank);

    // --- 1. FSM 意图分类 + 槽位 ---
    state_on_user_message(&s, "我今天累死了，你是不是不爱我了", 1000);
    s.turn_count = 1;
    fsm_update(&s, "我今天累死了，你是不是不爱我了");
    printf("[1] fsm intent=%s  slot_time=%s slot_person=%s slot_number=%s\n",
           intent_name(s.current_intent), s.slot_time, s.slot_person, s.slot_number);

    // --- 2. 情绪状态机：高强度愤怒 ---
    emotion_update(&s, "气死我了！！凭什么这样啊！！");
    printf("[2] emotion label=%s intensity=%d stage=%d  advice_allowed=%d  reply_cap=%d字\n",
           emo_name(s.emotion_label), s.emotion_intensity, s.emotion_stage,
           emotion_advice_allowed(&s), emotion_reply_length_cap(&s));
    char namebuf[64];
    emotion_name_template(&s, namebuf, sizeof(namebuf));
    printf("    emotion_name_template => \"%s\"\n", namebuf);

    // --- 3. 依恋类型：连续焦虑信号 ---
    attachment_update(&s, "你是不是不爱我了");
    attachment_update(&s, "又不理我，谁会喜欢我");
    attachment_update(&s, "你是不是烦我了");
    printf("[3] attachment_style=%s (votes anxious=%d avoidant=%d secure=%d)\n",
           attach_name(s.attachment_style),
           s.attachment_votes[0], s.attachment_votes[1], s.attachment_votes[2]);

    // --- 4. Gottman 四骑士硬约束 ---
    int bad  = gottman_check_reply(&s, "你总是这样想，我也没办法");
    int good = gottman_check_reply(&s, "我听到你了，慢慢说");
    printf("[4] gottman: bad_reply_pass=%d(expect 0)  good_reply_pass=%d(expect 1)\n", bad, good);

    // --- 5. 台阶检测（先制造吵架态） ---
    s.escalate_cnt = 1; s.cooling_down = 1;
    int step = repair_detect(&s, "你吃了吗");
    printf("[5] repair_detect(台阶)=>%d(expect 1)  emotional_bank=%d escalate_cnt=%d\n",
           step, s.emotional_bank, s.escalate_cnt);

    // --- 6. 修复通道升级：连续吵 7 轮 ---
    repair_reset();
    for (int i = 0; i < 7; i++) repair_turn();
    printf("[6] repair_channel upgrade=%d(expect 1)  msg=\"%s\"\n",
           repair_should_upgrade(), repair_msg());

    // --- 7. 信任门控 ---
    GateResult low  = trust_gate_check("invite", 20);
    GateResult high = trust_gate_check("invite", 70);
    printf("[7] trust_gate invite@ox20 allowed=%d(expect 0) reason=\"%s\"\n",
           low.allowed, low.reason);
    printf("    trust_gate invite@ox70 allowed=%d(expect 1)\n", high.allowed);

    printf("==== selftest done: %d modules integrated ====\n", rules_integrated_count());
}
