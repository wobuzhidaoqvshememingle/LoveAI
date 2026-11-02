/* rules/repair_channel.c — 床头吵架床尾和：微信吵架超过5轮转语音
 * 微信长篇大论=火上浇油，约见面/打电话修复效果好
 */
#include <stdio.h>

static int fight_turns = 0;
static int channel_upgraded = 0;

void repair_reset(void) { fight_turns = 0; channel_upgraded = 0; }

void repair_turn(void) {
    fight_turns++;
    if (fight_turns > 5 && !channel_upgraded) {
        channel_upgraded = 1;
    }
}

int repair_should_upgrade(void) { return channel_upgraded; }

const char *repair_msg(void) {
    if (!channel_upgraded) return "";
    return "微信吵了5轮了，别打字了。打个电话/约见面说，文字容易误会";
}

#ifdef REPAIR_TEST
int main(void) {
    for (int i = 0; i < 7; i++) repair_turn();
    printf("7轮后 upgrade=%d msg=%s\n", repair_should_upgrade(), repair_msg());
    return 0;
}
#endif
