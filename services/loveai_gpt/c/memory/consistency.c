/* memory/consistency.c — 路遥知马力：承诺兑现率
 * 记录你说过的事兑现了多少，低于70%就警告别乱承诺
 */
#include <stdio.h>

static int promised = 0;
static int kept = 0;

void consistency_promise(void) { promised++; }
void consistency_keep(void) { kept++; }

float consistency_rate(void) {
    if (promised == 0) return 1.0f;
    return (float)kept / promised;
}

int consistency_should_warn(void) {
    return promised >= 5 && consistency_rate() < 0.7f;
}

const char *consistency_warn_msg(void) {
    return "你最近承诺兑现率低于70%，别乱承诺了，做不到的别说";
}

#ifdef CONSISTENCY_TEST
int main(void) {
    for (int i = 0; i < 8; i++) { consistency_promise(); if (i % 3) consistency_keep(); }
    printf("承诺=%d 兑现=%d 率=%.2f warn=%d\n",
           promised, kept, consistency_rate(), consistency_should_warn());
    return 0;
}
#endif
