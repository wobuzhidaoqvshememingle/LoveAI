/* four_layer_test.c - 四层记忆模块自测（落库批次一 / 项目9）
 * 编译：gcc -O2 -std=gnu11 -Wall -o four_layer_test.exe four_layer_test.c four_layer.c -lm
 * 运行：four_layer_test.exe   （全部 PASS 时退出码 0，有 FAIL 时退出码 1）
 */
#include "four_layer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

/* 测试用临时持久化路径（c\memory\test_data\ 下，F 盘） */
#define LONG_PATH  "test_data\\mem_long.jsonl"
#define SLEEP_PATH "test_data\\mem_sleep.jsonl"

int main(void) {
    printf("=== 四层记忆 four_layer_test ===\n\n");

    MemStore s;
    CHECK(mem_init(&s, LONG_PATH, SLEEP_PATH) == 0, "mem_init 成功（目录自建）");

    /* ---- 1) ingest 与分层 ---- */
    printf("\n[1] ingest 四层/多类型\n");
    CHECK(mem_ingest(&s, "她养了一只橘猫叫橘子", MEM_L1_FACT, 0.8f) == 0, "ingest L1 事实");
    CHECK(mem_ingest(&s, "她最近加班很辛苦", MEM_EVENT, 0.6f) == 0, "ingest 事件");
    CHECK(mem_ingest(&s, "她说最讨厌香菜", MEM_PREF, 0.5f) == 0, "ingest 偏好");
    CHECK(mem_ingest(&s, "她那天哭得很伤心", MEM_EMOTION, 0.9f) == 0, "ingest 情绪");
    CHECK(mem_ingest(&s, "答应周六陪她看电影", MEM_PROMISE, 0.95f) == 0, "ingest 承诺");
    CHECK(s.short_n == 5, "短期层 5 条");
    CHECK(s.short_term[0].strength == 0.8f && s.short_term[0].layer == LAYER_SHORT,
          "strength 初始=importance 且入短期层");

    /* ---- 2) recall ---- */
    printf("\n[2] mem_recall 关键词召回\n");
    MemEntry *out = NULL; int n = 0;
    CHECK(mem_recall(&s, "橘猫", 3, &out, &n) == 0 && n >= 1, "召回'橘猫'命中");
    if (out) {
        CHECK(strstr(out[0].content_min, "橘猫") != NULL, "召回结果含关键词");
        free(out); out = NULL;
    }
    CHECK(mem_recall(&s, "不存在的词xyz", 3, &out, &n) == 0 && n == 0, "无匹配返回 0 条");

    /* ---- 3) decay 衰减、压缩、沉睡 ---- */
    printf("\n[3] mem_decay_tick 神经元衰减\n");
    /* 距今 300 天：now_days = 当前天数 + 300 */
    int64_t now_days = (int64_t)(time(NULL) / 86400) + 300;
    /* 情绪条目 importance=0.9, lambda=0.02, 300 天: 0.9*exp(-6)≈0.0022 <0.01 → 沉睡 */
    CHECK(mem_decay_tick(&s, now_days) > 0, "300 天衰减后产生沉睡迁移");
    /* 事实条目（lambda=0.002）300 天后 strength = 0.8*exp(-0.6) ≈ 0.439 → 未压缩未沉睡 */
    CHECK(s.short_term[0].layer != LAYER_SLEEP && s.short_term[0].strength > 0.4f,
          "L1 事实 300 天仍保强（慢衰减）");
    /* 情绪条目（lambda=0.02）300 天后 strength ≈ 0.0022 → <0.01 沉睡 */
    int emo_idx = -1;
    for (int i = 0; i < s.short_n; i++) if (s.short_term[i].type == MEM_EMOTION) { emo_idx = i; break; }
    if (emo_idx >= 0) {
        CHECK(s.short_term[emo_idx].strength < 0.01f, "情绪条目强度跌破 0.01");
        CHECK(s.short_term[emo_idx].layer == LAYER_SLEEP, "情绪条目沉入 LAYER_SLEEP");
    } else {
        CHECK(0, "情绪条目仍在短期数组中（应可见）");
    }
    /* 沉睡库已落盘 */
    FILE *sl = fopen(SLEEP_PATH, "rb");
    CHECK(sl != NULL, "沉睡库文件已创建");
    if (sl) {
        char line[1024];
        int has_keyword = 0;
        while (fgets(line, sizeof(line), sl)) {
            if (strstr(line, "\"keyword\":")) has_keyword = 1;
        }
        fclose(sl);
        CHECK(has_keyword, "沉睡库含最小单元 keyword");
    }

    /* ---- 4) awaken 唤醒重置 ---- */
    printf("\n[4] mem_awaken 唤醒\n");
    CHECK(mem_awaken(&s, "哭得很伤心") == 1, "唤醒命中沉睡情绪记忆");
    /* 唤醒后从沉睡库移除 */
    sl = fopen(SLEEP_PATH, "rb");
    if (sl) {
        char line[1024];
        int still = 0;
        while (fgets(line, sizeof(line), sl)) if (strstr(line, "哭得很伤心")) still = 1;
        fclose(sl);
        CHECK(still == 0, "唤醒后沉睡库已移除该条");
    }
    CHECK(mem_awaken(&s, "绝无此词") == 0, "未命中返回 0");

    /* ---- 5) prune 瘦身 ---- */
    printf("\n[5] mem_prune_sleep 瘦身\n");
    CHECK(mem_prune_sleep(&s) == 0, "prune 执行成功");

    /* ---- 6) 受保护内容 ---- */
    printf("\n[6] 受保护内容不沉睡\n");
    mem_ingest(&s, "用户原始需求: 保护这条不衰减", MEM_EVENT, 0.3f);
    CHECK(mem_decay_tick(&s, 9999) >= 0, "极端衰减不崩溃");
    /* 保护条目 content_min 含'用户原始需求'，不得被压缩改写为尾部带(压缩#) 或沉睡 */
    for (int i = 0; i < s.short_n; i++) {
        if (strstr(s.short_term[i].content_min, "用户原始需求")) {
            CHECK(strstr(s.short_term[i].content_min, "(压缩#") == NULL, "保护内容未被压缩");
            CHECK(s.short_term[i].layer != LAYER_SLEEP, "保护内容未沉睡");
        }
    }

    /* ---- 7) 持久化：新实例仍能召回旧数据 ---- */
    printf("\n[7] 持久化重启后仍在\n");
    MemStore s2;
    CHECK(mem_init(&s2, LONG_PATH, SLEEP_PATH) == 0, "重新 init 新实例");
    CHECK(s2.next_id > s.next_id || s2.next_id >= 6, "next_id 从持久化恢复（不重复）");
    MemEntry *out2 = NULL; int n2 = 0;
    CHECK(mem_recall(&s2, "橘猫", 3, &out2, &n2) == 0 && n2 >= 1, "重启后仍能召回'橘猫'");
    if (out2) { free(out2); }

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
