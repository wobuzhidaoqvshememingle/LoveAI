/* rules/meetup_push.c — 见面三分情：聊太久没见面就推约会
 * 民间俗语：见面三分情，打字3句不如见面1分钟
 */
#include <stdio.h>

static int chat_days = 0;
static int meetup_done = 0;

void meetup_set_chat_days(int d) { chat_days = d; }
void meetup_done_now(void) { meetup_done = 1; }

int should_push_meetup(void) {
    return chat_days > 14 && !meetup_done;
}

const char *meetup_suggest(void) {
    if (!should_push_meetup()) return "";
    if (chat_days > 30)
        return "聊了一个月还没见？再拖线上感固化，这周约个咖啡";
    return "聊得不错，可以试着约个短见面（咖啡/散步1小时）";
}

#ifdef MEETUP_TEST
int main(void) {
    meetup_set_chat_days(10);
    printf("10天: push=%d '%s'\n", should_push_meetup(), meetup_suggest());
    meetup_set_chat_days(20);
    printf("20天: push=%d '%s'\n", should_push_meetup(), meetup_suggest());
    meetup_set_chat_days(40);
    printf("40天: push=%d '%s'\n", should_push_meetup(), meetup_suggest());
    return 0;
}
#endif
