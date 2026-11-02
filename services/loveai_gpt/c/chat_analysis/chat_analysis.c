// chat_analysis.c - 聊天记录诊断实现
#include "chat_analysis.h"
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <math.h>

// ---- 词典 ----
static const char *avoid_words[] = {
    "我没事", "没事啊", "还好", "随便", "都行", "你决定", "无所谓",
    "嗯", "哦", "啊", "哈哈", "呵呵", "在忙", "忙呢", "待会说",
    "不想说", "不想聊", "没什么", NULL
};

static const char *overreach_words[] = {
    "你在哪", "跟谁", "在干嘛", "又去哪", "为什么不回", "怎么不回",
    "你是不是不爱我", "你是不是烦我", "你是不是喜欢别人",
    "你到底", "你每次都", "你从来都", "你又", "你总是",
    "回我", "说话", "你倒是", NULL
};

static const char *test_words[] = {
    "你是不是烦我", "你是不是不爱我", "你是不是喜欢别人",
    "你到底喜不喜欢我", "你心里到底有没有我",
    "我们什么关系", "你把我当什么", NULL
};

static const char *escalate_words[] = {
    "你有病", "你疯了", "滚", "分手", "拉黑", "你算什么",
    "你滚", "别联系", "够了", "受够了", "不可理喻",
    "你每次都这样", "你从来都不", NULL
};

static const char *cold_replies[] = {
    "嗯", "哦", "啊", "哦嗯", "嗯嗯", "哦哦", "哈哈", "呵呵",
    "好", "行", "可以", "知道了", NULL
};

static int contains_any(const char *text, const char **words) {
    for (int i = 0; words[i]; i++) {
        if (strstr(text, words[i])) return 1;
    }
    return 0;
}

static int is_cold_reply(const char *text) {
    // 短回复且命中冷淡词
    int len = 0; while (text[len]) len++;
    if (len > 10) return 0;
    return contains_any(text, cold_replies);
}

// ---- 解析聊天记录 ----
static int parse_turns(const char *chat, Turn *turns, int max_turns) {
    int n = 0;
    const char *p = chat;
    while (*p && n < max_turns) {
        // 找 "用户:" 或 "蛋卷:"
        int speaker = -1;
        if (strncmp(p, "用户:", 3) == 0) { speaker = 0; p += 3; }
        else if (strncmp(p, "蛋卷:", 3) == 0) { speaker = 1; p += 3; }
        else if (strncmp(p, "User:", 5) == 0) { speaker = 0; p += 5; }
        else if (strncmp(p, "AI:", 3) == 0) { speaker = 1; p += 3; }
        else { p++; continue; }

        // 读到下一个说话人或换行结束
        char *dst = turns[n].text;
        int dlen = 0;
        while (*p && *p != '\n' && dlen < MAX_TEXT - 1) {
            dst[dlen++] = *p++;
        }
        dst[dlen] = 0;
        // trim trailing spaces
        while (dlen > 0 && (dst[dlen-1] == ' ' || dst[dlen-1] == '\r')) {
            dst[--dlen] = 0;
        }
        turns[n].speaker = speaker;
        turns[n].len = dlen;
        n++;
        // 跳到下一行
        while (*p && *p != '\n') p++;
        if (*p == '\n') p++;
    }
    return n;
}

void chat_analyze(const char *chat_text, ChatDiagnosis *out) {
    memset(out, 0, sizeof(*out));
    out->topic_drought_at = -1;
    strcpy(out->avoider, "none");
    strcpy(out->over_reacher, "none");

    Turn turns[MAX_TURNS];
    int n = parse_turns(chat_text, turns, MAX_TURNS);
    if (n < 4) {
        strcpy(out->core_verdict, "对话太短，无法诊断");
        strcpy(out->next_action, "再多聊几轮再来分析");
        strcpy(out->script_line, "（对话样本不足）");
        return;
    }

    // ---- 统计 ----
    int user_cold_streak = 0, partner_cold_streak = 0;
    int max_user_streak = 0, max_partner_streak = 0;
    int cur_speaker = -1, cur_streak = 0;

    for (int i = 0; i < n; i++) {
        if (turns[i].speaker == 0) {
            out->user_msgs++;
            out->user_total_len += turns[i].len;
        } else {
            out->partner_msgs++;
            out->partner_total_len += turns[i].len;
        }

        // 连发检测
        if (turns[i].speaker == cur_speaker) {
            cur_streak++;
        } else {
            if (cur_speaker == 0 && cur_streak >= 3) max_user_streak = cur_streak;
            if (cur_speaker == 1 && cur_streak >= 3) max_partner_streak = cur_streak;
            cur_speaker = turns[i].speaker;
            cur_streak = 1;
        }

        // 冷淡回复连续计数
        if (is_cold_reply(turns[i].text)) {
            if (turns[i].speaker == 0) user_cold_streak++;
            else partner_cold_streak++;
        } else {
            if (turns[i].speaker == 0) user_cold_streak = 0;
            else partner_cold_streak = 0;
        }

        // 测试行为
        if (contains_any(turns[i].text, test_words)) out->test_count++;

        // 吵架升级
        if (contains_any(turns[i].text, escalate_words)) out->escalate_hits++;
    }
    if (cur_speaker == 0 && cur_streak >= 3) max_user_streak = cur_streak;
    if (cur_speaker == 1 && cur_streak >= 3) max_partner_streak = cur_streak;

    out->burst_count = (max_user_streak >= 3) + (max_partner_streak >= 3);
    out->cold_reply_streak = user_cold_streak > partner_cold_streak ? user_cold_streak : partner_cold_streak;

    // ---- 失衡比 ----
    int total = out->user_msgs + out->partner_msgs;
    if (total > 0) {
        double ratio = (double)out->user_msgs / total;
        out->imbalance = ratio; // >0.6 = user主导, <0.4 = partner主导
    }

    // ---- 回避者判定 ----
    int user_avoid = 0, partner_avoid = 0;
    int user_over = 0, partner_over = 0;
    for (int i = 0; i < n; i++) {
        if (contains_any(turns[i].text, avoid_words)) {
            if (turns[i].speaker == 0) user_avoid++; else partner_avoid++;
        }
        if (contains_any(turns[i].text, overreach_words)) {
            if (turns[i].speaker == 0) user_over++; else partner_over++;
        }
    }
    if (partner_avoid > user_avoid + 1) strcpy(out->avoider, "partner");
    else if (user_avoid > partner_avoid + 1) strcpy(out->avoider, "user");

    // ---- 过度索取判定 ----
    if (user_over > partner_over + 1) strcpy(out->over_reacher, "user");
    else if (partner_over > user_over + 1) strcpy(out->over_reacher, "partner");

    // ---- 话题枯竭检测：连续3轮都是短回复/冷淡词 ----
    int drought_run = 0;
    for (int i = 0; i < n; i++) {
        if (is_cold_reply(turns[i].text) || turns[i].len < 5) {
            drought_run++;
            if (drought_run >= 3 && out->topic_drought_at < 0) {
                out->topic_drought_at = i - 2;
            }
        } else {
            drought_run = 0;
        }
    }

    // ---- 综合诊断 ----
    // 童锦程 5 心智模型门禁
    int m1_too_thirsty = (out->imbalance > 0.65 && out->user_total_len > out->partner_total_len * 1.5) ||
                         max_user_streak >= 3;
    int m2_needs_step = (out->escalate_hits > 0) || partner_cold_streak >= 3;
    int m3_dont_test = out->test_count >= 2;
    int m4_insecurity = out->test_count >= 1 || user_over >= 2;
    int m5_phase_shift = out->escalate_hits >= 2;

    // 生成 verdict
    if (out->escalate_hits >= 2) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "吵架升级中，双方情绪都在高点，继续对话只会火上浇油");
        snprintf(out->next_action, sizeof(out->next_action),
            "暂停24小时，不要解释不要道歉，等情绪降温再谈");
        snprintf(out->script_line, sizeof(out->script_line),
            "我现在情绪有点上头，先不聊了，明天再好好说。");
    } else if (m1_too_thirsty) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "你发得太多太长，对方在被动接收，吸引力在下降");
        snprintf(out->next_action, sizeof(out->next_action),
            "降温：减少主动联系频率，把注意力放回自己生活");
        snprintf(out->script_line, sizeof(out->script_line),
            "（先不主动发消息，等她找你。她找你时回复别超过她的长度）");
    } else if (strcmp(out->avoider, "partner") == 0) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "对方在回避：回复短、用'没事'搪塞，可能需要空间或有情绪没说");
        snprintf(out->next_action, sizeof(out->next_action),
            "给台阶别死磕：不要追问'你怎么了'，留一个开放但不施压的话头");
        snprintf(out->script_line, sizeof(out->script_line),
            "看你今天话不多，可能累了吧。我先不打扰，想聊了随时找我。");
    } else if (strcmp(out->over_reacher, "user") == 0) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "你在过度索取确认：查岗、反复问'你是不是不爱我'，这会把人推远");
        snprintf(out->next_action, sizeof(out->next_action),
            "停止测试行为：安全感不能从对方嘴里要出来，先稳住自己");
        snprintf(out->script_line, sizeof(out->script_line),
            "（不再问'你是不是烦我了'这类问题。把查岗换成分享自己的日常）");
    } else if (strcmp(out->over_reacher, "partner") == 0) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "对方在过度索取确认：查岗、反复要承诺，这是不安全感的表现");
        snprintf(out->next_action, sizeof(out->next_action),
            "不要跟着焦虑走：给一次明确回应就够，不要被拖着反复解释");
        snprintf(out->script_line, sizeof(out->script_line),
            "我在加班，忙完找你。（说完就放下手机，不要继续解释）");
    } else if (out->topic_drought_at >= 0) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "对话在第%d轮后进入话题枯竭，双方都在敷衍", out->topic_drought_at);
        snprintf(out->next_action, sizeof(out->next_action),
            "换话题或结束：硬聊不如不聊，留个好印象下次再开");
        snprintf(out->script_line, sizeof(out->script_line),
            "今天先聊到这，我去忙了。下次跟你说个好玩的事。");
    } else if (out->imbalance > 0.6) {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "对话基本是你在撑着，对方回应少但还在回");
        snprintf(out->next_action, sizeof(out->next_action),
            "观察：她是忙还是没兴趣？再给2-3轮看她会不会主动");
        snprintf(out->script_line, sizeof(out->script_line),
            "（这轮你结束对话，看她会不会主动开启下一轮）");
    } else {
        snprintf(out->core_verdict, sizeof(out->core_verdict),
            "对话基本健康，有来有回，没有明显的失衡或回避");
        snprintf(out->next_action, sizeof(out->next_action),
            "保持节奏：继续现在的沟通方式，不用刻意调整");
        snprintf(out->script_line, sizeof(out->script_line),
            "（维持现状即可）");
    }
}
