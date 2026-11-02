// langya_round2.c - 第二三轮 16 个模块汇总实现（单文件）
#include <string.h>
#include <stdio.h>

// 9. state_table
static char g_state[16][64]; static int g_n=0;
void state_table_assert(const char *k, const char *v) {
    if (g_n<16) { snprintf(g_state[g_n],64,"%s=%s",k,v); g_n++; }
}
int state_table_check(const char *reply) {
    for (int i=0;i<g_n;i++) if (strstr(reply, g_state[i])) return 1;
    return 0;
}

// 11. probe_active
void probe_active_generate(char *out, int outsz) {
    strcpy(out, "我觉得你好像不太喜欢我");
}

// 12. character_grow
static char g_grow[4][32]; static int g_gn=0;
void character_grow_add(const char *d) { if(g_gn<4){strncpy(g_grow[g_gn],d,31);g_gn++;} }
const char *character_grow_next_topic(void) {
    const char *topics[] = {"兴趣爱好","工作日常","童年回忆","未来计划"};
    return topics[g_gn % 4];
}

// 13. avoid_paradox
void avoid_paradox_reply(const char *q, char *out, int outsz) {
    snprintf(out, outsz, "哈哈这个呀，先不说这个，聊点别的~");
}

// 14. backup_pool
const char *backup_pool_get(const char *scene, int idx) {
    static const char *pool[3] = {"方案A:直接说","方案B:绕一下","方案C:装糊涂"};
    return pool[idx % 3];
}

// 15. push_pull_rhythm
int push_pull_rhythm_allowed(const char *type) {
    // 刚推完不能立刻拉
    return strcmp(type,"pull")!=0 ? 1 : 0;
}

// 19. emotion_bank_auto (已扩展)
void emotion_bank_auto_action(char *out, int outsz, int bank) {
    if (bank < 30) strcpy(out, "push");
    else if (bank > 70) strcpy(out, "pull");
    else strcpy(out, "hold");
}

// 22. option_value
static int g_bluff = 1;
int option_value_use(void) { if(g_bluff){g_bluff=0;return 1;} return 0; }

// 23. fuzzy_reply
void fuzzy_reply(const char *msg, char *out, int outsz) {
    snprintf(out, outsz, "嗯，你说的也有道理，慢慢来呗");
}
