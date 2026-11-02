/* rules/detour.c — 迂回策略：不直接表达目的，绕弯子达到效果
 * 例：想约吃饭不说"出来吃饭"，说"发现一家店不错刚好路过"
 * 迂回程度按关系阶段调整：陌生→高迂回，熟了→可以直接
 */
#include <string.h>
#include <stdio.h>

typedef enum { STAGE_STRANGER, STAGE_FLIRT, STAGE_CLOSE, STAGE_COMFORT } Stage;

static Stage cur_stage = STAGE_STRANGER;

void detour_set_stage(Stage s) { cur_stage = s; }

/* 直接表达的短语库 */
static struct { const char *direct; const char *detour; } table[] = {
    {"出来吃饭吧", "发现一家店不错，刚好路过你那边"},
    {"做我女朋友吧", "下次我们一起去XX吧，就当约会"},
    {"你想我了吗", "今天路过那个XX，想起你上次说过"},
    {"我们什么时候见", "这周末天气不错，要不要出去走走"},
    {"你是不是生气了", "感觉你这两天话少，忙吗"},
    {NULL, NULL}
};

/* 把直接表达改写成迂回版。返回改写后的句子，不需要改则返回原句 */
const char *detour_rewrite(const char *direct) {
    /* 太熟了不需要迂回 */
    if (cur_stage >= STAGE_COMFORT) return direct;
    for (int i = 0; table[i].direct; i++) {
        if (strstr(direct, table[i].direct)) {
            return table[i].detour;
        }
    }
    return direct;
}

/* 迂回程度 0-3：越高越要绕 */
int detour_level(void) {
    switch (cur_stage) {
        case STAGE_STRANGER: return 3;
        case STAGE_FLIRT: return 2;
        case STAGE_CLOSE: return 1;
        case STAGE_COMFORT: return 0;
    }
    return 1;
}

#ifdef DETOUR_TEST
int main(void) {
    detour_set_stage(STAGE_STRANGER);
    printf("陌生阶段: '%s' -> '%s'\n", "出来吃饭吧", detour_rewrite("出来吃饭吧"));
    detour_set_stage(STAGE_COMFORT);
    printf("熟了阶段: '%s' -> '%s'\n", "出来吃饭吧", detour_rewrite("出来吃饭吧"));
    printf("迂回程度: %d\n", detour_level());
    return 0;
}
#endif
