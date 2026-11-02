// ex_recovery.c - 分手挽回 5 阶段状态机
#include "ex_recovery.h"
#include <stdio.h>
#include <string.h>

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

const char *ex_stage_name(ExStage s) {
    switch (s) {
        case EX_ACUTE: return "急性期";
        case EX_NO_CONTACT: return "断联期";
        case EX_CLARIFYING: return "厘清期";
        case EX_FIRST_PING: return "首次试探期";
        case EX_REBUILDING: return "重建信任期";
        case EX_SOLIDIFYING: return "巩固期";
        case EX_STOPPED: return "已终止";
        default: return "未知";
    }
}

ExStage ex_advance(ExStage cur, int days, int score) {
    if (cur == EX_STOPPED) return EX_STOPPED;
    // 红旗在外部已判断
    if (cur == EX_ACUTE && days >= 3) return EX_NO_CONTACT;
    if (cur == EX_NO_CONTACT && days >= 21) return EX_CLARIFYING;
    if (cur == EX_CLARIFYING && score >= 5) return EX_FIRST_PING;
    if (cur == EX_FIRST_PING && score >= 8) return EX_REBUILDING;
    if (cur == EX_REBUILDING && score >= 10) return EX_SOLIDIFYING;
    return cur;
}

void ex_stage_advice(ExStage s, int days, char *buf, int bufsz) {
    switch (s) {
        case EX_ACUTE:
            snprintf(buf, bufsz, "刚分手，先稳住自己。允许难过但不做决定、不发小作文、不找共同朋友传话。");
            break;
        case EX_NO_CONTACT:
            snprintf(buf, bufsz, "断联第%d天。建议至少保持21天不主动联系——不是冷战，是给双方情绪冷却和自我重建的空间。", days);
            break;
        case EX_CLARIFYING:
            snprintf(buf, bufsz, "厘清期：复盘分手真正原因（不是你猜的那个）。写下3个核心矛盾，判断是否可解决。");
            break;
        case EX_FIRST_PING:
            snprintf(buf, bufsz, "首次试探：发一条低压力、低需求的消息（分享个共同回忆/请教个小事），不追问关系、不提复合。");
            break;
        case EX_REBUILDING:
            snprintf(buf, bufsz, "重建信任期：用行动一致性替代口头承诺。每周1-2次轻接触，观察对方是否主动。");
            break;
        case EX_SOLIDIFYING:
            snprintf(buf, bufsz, "巩固期：当双方都主动、冲突能修复、未来有共识时，再谈复合。不要急着定义关系。");
            break;
        case EX_STOPPED:
            snprintf(buf, bufsz, "流程已终止（红旗触发）。");
            break;
    }
}

void no_contact_timer(int days, char *buf, int bufsz) {
    int remain = 21 - days;
    if (remain < 0) remain = 0;
    snprintf(buf, bufsz, "已断联 %d 天，建议再保持 %d 天（累计21天为基础线）。", days, remain);
}

int no_contact_relapse(const char *msg) {
    if (!msg) return 0;
    if (contains(msg, "偷看") || contains(msg, "视奸") || contains(msg, "看了他朋友圈") ||
        contains(msg, "看了她微博") || contains(msg, "喝多了") || contains(msg, "酒后") ||
        contains(msg, "忍不住发") || contains(msg, "发了消息")) return 1;
    return 0;
}

int signal_score(const char *msg, char *buf, int bufsz) {
    int score = 0;
    if (!msg) { snprintf(buf, bufsz, "无消息"); return 0; }
    // 正向
    if (contains(msg, "你最近") || contains(msg, "在干嘛") || contains(msg, "在吗")) score += 3;  // 主动发起
    if (strlen(msg) > 80) score += 2;  // 字数多（UTF-8中文3字节/字，>80字节≈27字）
    if (contains(msg, "？") || contains(msg, "?") || contains(msg, "怎么")) score += 2;  // 提问
    if (contains(msg, "记得") || contains(msg, "以前") || contains(msg, "那年")) score += 3;  // 共同回忆
    // 负向
    if (contains(msg, "哦") || contains(msg, "嗯") || contains(msg, "呵")) score -= 2;  // 单字
    if (contains(msg, "新对象") || contains(msg, "我有女朋友") || contains(msg, "我有男朋友") ||
        contains(msg, "新欢")) score -= 5;
    if (contains(msg, "别联系") || contains(msg, "别再联系") || contains(msg, "别再找我") ||
        contains(msg, "放下了") || contains(msg, "别找我")) score -= 5;
    // 建议
    if (score >= 5) snprintf(buf, bufsz, "信号分=%d，正向信号强，可以尝试低压力复联。", score);
    else if (score <= -5) snprintf(buf, bufsz, "信号分=%d，负向信号强，建议放弃复合、专注自己。", score);
    else snprintf(buf, bufsz, "信号分=%d，中性，继续观察不要急着行动。", score);
    return score;
}

int red_flag_check(const char *msg, char *buf, int bufsz) {
    if (!msg) return 0;
    if (contains(msg, "打") || contains(msg, "暴力") || contains(msg, "跟踪") ||
        contains(msg, "监视") || contains(msg, "控制") || contains(msg, "你敢") ||
        contains(msg, "废物") || contains(msg, "贱")) {
        snprintf(buf, bufsz, "🚩 红旗触发：这是安全问题，不是复合问题。请优先保护自己，必要时报警/求助。");
        return 1;
    }
    return 0;
}

int readiness_quiz(const int answers[15], char *buf, int bufsz) {
    int score = 0;
    for (int i = 0; i < 15; i++) score += answers[i];  // 每题0或1，满分15
    // 折算 0-30
    score *= 2;
    if (score < 16) snprintf(buf, bufsz, "准备度=%d/30，不建议现在ping。先把自己过好。", score);
    else if (score >= 23) snprintf(buf, bufsz, "准备度=%d/30，可进入重建期。", score);
    else snprintf(buf, bufsz, "准备度=%d/30，中等，再观察1-2周。", score);
    return score;
}
