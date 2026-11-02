/* rules/global_optimum.c — 局部最优解错误：检测"安全话题打转"
 * 贪婪算法每次选当前最安全的话题，但一直不推进关系=局部最优陷阱
 * 连续 N 轮没话题升级/没邀约/没情感表达 = stuck
 */
#include <string.h>
#include <stdio.h>

#define STUCK_ROUNDS 10

static int safe_streak = 0;
static char last_suggestion[128] = "";

/* 判断这一轮对话是不是"安全话题"（日常/天气/吃了吗，没有推进） */
static const char *deep_words[] = {
    "你觉得", "我们以后", "想见你", "喜欢你", "一起去",
    "周末", "下次", "为什么", "你怎么想", "认真", NULL
};

int is_safe_topic(const char *msg) {
    for (int i = 0; deep_words[i]; i++)
        if (strstr(msg, deep_words[i])) return 0;  /* 有深入词=不safe */
    return 1;
}

void global_optimum_feed(const char *msg) {
    if (is_safe_topic(msg)) safe_streak++;
    else safe_streak = 0;
}

int global_optimum_stuck(void) {
    return safe_streak >= STUCK_ROUNDS;
}

const char *global_optimum_suggest(void) {
    if (!global_optimum_stuck()) return "";
    /* 根据打转转的轮数给建议 */
    if (safe_streak >= 20)
        return "已经20轮都在日常寒暄，必须升级了：直接约见面";
    if (safe_streak >= 15)
        return "15轮没深入了，试试聊她的童年/梦想/为什么喜欢你";
    return "10轮安全话题打转，该推进了：抛个稍深的话题或邀约";
}

#ifdef GLOBAL_TEST
int main(void) {
    /* 模拟10轮安全话题 */
    const char *safe[] = {"吃了吗", "今天好热", "上班了", "刚下班", "好累",
                          "明天见", "哈哈", "哦", "好的", "行"};
    for (int i = 0; i < 10; i++) {
        global_optimum_feed(safe[i]);
        printf("轮%d safe_streak=%d stuck=%d\n", i+1, safe_streak, global_optimum_stuck());
    }
    printf("建议: %s\n", global_optimum_suggest());
    /* 插一句深入话题 */
    global_optimum_feed("我觉得我们下次可以一起去看电影");
    printf("深入一轮后 stuck=%d\n", global_optimum_stuck());
    return 0;
}
#endif
