/* observe_act_loop.c — 观察→决策→操作→再观察 循环（借鉴 FIRERPA）
 * 三级 fallback：UI 树 → OCR → 图像匹配
 */
#include <stdio.h>
#include <string.h>

typedef enum { READ_UI_TREE, READ_OCR, READ_IMAGE_MATCH } ReadTier;

typedef struct {
    ReadTier tier;
    int max_rounds;
    int current_round;
} Loop;

void loop_init(Loop *l, int max_rounds) {
    l->tier = READ_UI_TREE;  /* 首选 UI 树 */
    l->max_rounds = max_rounds;
    l->current_round = 0;
}

/* 观察：读屏幕内容，返回 0 成功 */
static int observe(Loop *l, char *out, int outlen) {
    switch (l->tier) {
        case READ_UI_TREE:
            printf("  [观察] UI 树读...\n");
            /* 模拟 UI 树有时拿不到 */
            if (l->current_round == 1) {
                strncpy(out, "UI树: 微信窗口标题=微信, 消息列表=[3条]", outlen-1);
                return 0;
            }
            printf("  [观察] UI 树失败，降级 OCR\n");
            l->tier = READ_OCR;
            return -1;
        case READ_OCR:
            printf("  [观察] OCR 读...\n");
            strncpy(out, "OCR: 检测到文字=[今天好热][吃了吗][周末去哪]", outlen-1);
            return 0;
        case READ_IMAGE_MATCH:
            printf("  [观察] 图像匹配...\n");
            strncpy(out, "图像匹配: 找到输入框位置(800,600)", outlen-1);
            return 0;
    }
    return -1;
}

/* 决策：根据观察结果选动作 */
static int decide(const char *observation, char *action, int alen) {
    if (strstr(observation, "周末去哪")) {
        snprintf(action, alen, "回复候选: 提议周末一起去咖啡馆");
    } else if (strstr(observation, "吃了吗")) {
        snprintf(action, alen, "回复候选: 聊美食");
    } else {
        snprintf(action, alen, "回复候选: 闲聊");
    }
    return 0;
}

/* 操作：模拟人工输入 */
static int act(const char *action) {
    printf("  [操作] 模拟人工打字: %s (100-300ms随机间隔)\n", action);
    return 0;
}

/* 主循环 */
void loop_run(Loop *l) {
    char obs[256], act_buf[256];
    while (l->current_round < l->max_rounds) {
        l->current_round++;
        printf("=== 第 %d 轮 ===\n", l->current_round);
        if (observe(l, obs, sizeof(obs)) != 0) continue;
        printf("  观察结果: %s\n", obs);
        decide(obs, act_buf, sizeof(act_buf));
        printf("  决策: %s\n", act_buf);
        act(act_buf);
    }
}

#ifdef LOOP_TEST
int main(void) {
    Loop l;
    loop_init(&l, 3);
    loop_run(&l);
    return 0;
}
#endif
