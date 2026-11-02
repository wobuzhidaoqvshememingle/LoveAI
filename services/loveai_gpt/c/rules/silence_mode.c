/* rules/silence_mode.c — 祸从口出：她生气时进沉默模式
 * 她连续2条消息带情绪词时，不发长消息，只发关心/表情
 */
#include <string.h>
#include <stdio.h>

static const char *anger_words[] = {
    "生气", "失望", "算了", "烦", "滚", "不想说", "随便你", NULL
};

static int quiet_mode = 0;
static int calm_streak = 0;

int msg_is_angry(const char *msg) {
    for (int i = 0; anger_words[i]; i++)
        if (strstr(msg, anger_words[i])) return 1;
    return 0;
}

void silence_feed(const char *msg) {
    if (msg_is_angry(msg)) {
        quiet_mode = 1;
        calm_streak = 0;
    } else if (quiet_mode) {
        calm_streak++;
        if (calm_streak >= 3) quiet_mode = 0;
    }
}

int silence_is_on(void) { return quiet_mode; }

const char *silence_reply_guidance(void) {
    if (!quiet_mode) return "正常聊";
    return "她在气头上，别讲道理别辩解。"
           "只发1-3字关心或抱抱表情，等她情绪过了再解释";
}

#ifdef SILENCE_TEST
int main(void) {
    silence_feed("我真的对你很失望");
    printf("quiet=%d guidance=%s\n", silence_is_on(), silence_reply_guidance());
    silence_feed("嗯"); silence_feed("好"); silence_feed("吃了");
    printf("3条平静后 quiet=%d\n", silence_is_on());
    return 0;
}
#endif
