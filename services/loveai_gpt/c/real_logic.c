// real_logic.c - 12 个模块真逻辑（不是壳子）
#include <string.h>
#include <stdio.h>
#include <math.h>

// 1. probe_detect 真词典匹配
int real_probe_detect(const char *msg, char *type, int sz) {
    if (strstr(msg, "你是不是烦我") || strstr(msg, "你把我当什么")) {
        strcpy(type, "确认试探"); return 1;
    }
    if (strstr(msg, "你以前") || strstr(msg, "你前任")) {
        strcpy(type, "过往试探"); return 1;
    }
    if (strstr(msg, "你爱我吗") || strstr(msg, "你喜欢我吗")) {
        strcpy(type, "感情试探"); return 1;
    }
    return 0;
}

// 2. grice_violation 真分析违反哪个准则
void real_grice(const char *msg, char *maxim, char *implied, int sz) {
    // 量准则：信息多少
    if (strstr(msg, "嗯") || strstr(msg, "哦")) { strcpy(maxim,"量准则"); strcpy(implied,"信息太少，敷衍"); return; }
    if (strstr(msg, "是不是")) { strcpy(maxim,"量准则"); strcpy(implied,"问得太直接，试探"); return; }
    // 质准则：真假
    if (strstr(msg, "你可真行")) { strcpy(maxim,"质准则"); strcpy(implied,"反话嘲讽"); return; }
    // 关系准则：相关
    if (strstr(msg, "呵呵")) { strcpy(maxim,"关系准则"); strcpy(implied,"敷衍转移"); return; }
    // 方式准则：清楚
    strcpy(maxim,"方式准则"); strcpy(implied,"正常");
}

// 3. pragmatic_interpret 真结合上下文
void real_pragmatic(const char *msg, const char *ctx, char *out, int sz) {
    if (strstr(ctx, "吵架") && strcmp(msg,"嗯")==0) {
        snprintf(out, sz, "（吵架后说嗯=敷衍/不想吵了）");
    } else if (strstr(ctx, "约会") && strcmp(msg,"嗯")==0) {
        snprintf(out, sz, "（约会说嗯=开心/同意）");
    } else {
        snprintf(out, sz, "（无上下文）%s", msg);
    }
}

// 4. nash_position 真判断双方位置
void real_nash(int my_warmth, int their_warmth, char *mine, char *theirs, char *opt, int sz) {
    snprintf(mine, sz, my_warmth>50 ? "warm":"cold");
    snprintf(theirs, sz, their_warmth>50 ? "warm":"cold");
    if (my_warmth>50 && their_warmth>50) strcpy(opt,"互相温暖");
    else if (my_warmth>50 && their_warmth<=50) strcpy(opt,"我先暖，等他动");
    else strcpy(opt,"保持距离");
}

// 5. trust_gate 真门控
int real_trust_gate(int ox, const char *feat, char *reason, int sz) {
    if (strcmp(feat,"counter")==0 && ox<30) { strcpy(reason,"ox<30禁反制"); return 0; }
    if (strcmp(feat,"invite")==0 && ox<50) { strcpy(reason,"ox<50禁邀约"); return 0; }
    strcpy(reason,"放行"); return 1;
}

// 6. mirror_style 真读对方消息长度
int real_mirror_len(int their_len) {
    if (their_len < 10) return 20;   // 对方短我也短
    if (their_len < 30) return 40;
    return 80;
}

// 7. character_grow 真记录已补细节
static char g_grown[4][32]; static int g_gn=0;
void real_grow_add(const char *d) { if(g_gn<4){strncpy(g_grown[g_gn],d,31);g_gn++;} }
const char *real_grow_next(void) {
    const char *t[] = {"兴趣","工作","家庭","未来"};
    return t[g_gn%4];
}

// 8. fuzzy_reply 真在模糊场景输出
void real_fuzzy(int is_ambiguous, const char *ctx, char *out, int sz) {
    if (is_ambiguous) strcpy(out, "嗯，你说的也有道理，慢慢来呗");
    else snprintf(out, sz, "（明确回复）%s", ctx);
}

// 9. cognitive_load 真数信息点
int real_cog_load(const char *reply) {
    int n = 0;
    const unsigned char *p = (const unsigned char *)reply;
    while (*p) {
        // UTF-8 标点：，= EF BC 8C  。= E3 80 82  ；= EF BC 9B  ！= EF BC 81  ？= EF BC 9F  、= E3 80 81
        if (p[0]==0xEF && p[1]==0xBC && (p[2]==0x8C||p[2]==0x9B||p[2]==0x81||p[2]==0x9F)) { n++; p+=3; }
        else if (p[0]==0xE3 && p[1]==0x80 && (p[2]==0x82||p[2]==0x81)) { n++; p+=3; }
        else p++;
    }
    return n+1 <= 3 ? 1 : 0;
}

// 10. consistency_check 真对比历史
int real_consistency(const char *reply, const char *hist) {
    if (strstr(hist,"加班") && strstr(reply,"在外面")) return 0;
    if (strstr(hist,"单身") && strstr(reply,"我对象")) return 0;
    return 1;
}

// 11. preflight 真逐项检查
int real_preflight(const char *reply, const char *hist, char *issues, int sz) {
    int ok=1; issues[0]=0;
    if (!real_consistency(reply,hist)) { strcat(issues,"露馅; "); ok=0; }
    if (strlen(reply)>100) { strcat(issues,"太长; "); ok=0; }
    return ok;
}

// 12. emotion_bank 真更新
static int g_bank=50;
void real_bank_deposit(int amt) { g_bank+=amt; if(g_bank>100)g_bank=100; }
int real_bank_get(void) { return g_bank; }
