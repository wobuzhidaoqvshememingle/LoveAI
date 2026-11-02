/* rules/reopen_tone.c — 伸手不打笑脸人：复联必须正向开场
 * 吵架/断联后第一条消息，不能道歉开头，要正向钩子
 */
#include <string.h>
#include <stdio.h>

static const char *bad_openers[] = {
    "对不起", "我错了", "抱歉", "是我不好", "我不该", NULL
};

int reopen_is_bad_opener(const char *msg) {
    for (int i = 0; bad_openers[i]; i++) {
        if (strstr(msg, bad_openers[i])) return 1;
    }
    return 0;
}

const char *reopen_fix_suggest(const char *orig) {
    if (!reopen_is_bad_opener(orig)) return orig;
    return "发个轻松的表情包/分享一件好玩的事开头，别直接道歉。"
           "比如：'今天路过你上次说的那家奶茶店了'";
}

#ifdef REOPEN_TEST
int main(void) {
    printf("'对不起我错了' bad=%d\n", reopen_is_bad_opener("对不起我错了"));
    printf("'今天好热' bad=%d\n", reopen_is_bad_opener("今天好热"));
    printf("fix: %s\n", reopen_fix_suggest("对不起我错了"));
    return 0;
}
#endif
