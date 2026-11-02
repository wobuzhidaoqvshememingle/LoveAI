// chat_cli.c - 聊天记录诊断 CLI
// 编译: gcc -O2 -o chat_analysis_cli.exe chat_cli.c chat_analysis.c -lm
#include <stdio.h>
#include <string.h>

// 前置声明
typedef struct {
    double imbalance;
    char avoider[32];
    char over_reacher[32];
    int topic_drought_at;
    int test_count;
    int escalate_hits;
    int user_msgs;
    int partner_msgs;
    int user_total_len;
    int partner_total_len;
    int cold_reply_streak;
    int burst_count;
    char core_verdict[128];
    char next_action[128];
    char script_line[256];
} ChatDiagnosis;

void chat_analyze(const char *chat_text, ChatDiagnosis *out);

static char buf[65536];

int main(int argc, char **argv) {
    const char *chat = NULL;
    const char *file = NULL;
    for (int i = 1; i < argc - 1; i++) {
        if (strcmp(argv[i], "--chat") == 0) chat = argv[i + 1];
        if (strcmp(argv[i], "--file") == 0) file = argv[i + 1];
    }

    if (file) {
        FILE *f = fopen(file, "r");
        if (!f) { printf("无法打开文件: %s\n", file); return 1; }
        size_t n = fread(buf, 1, sizeof(buf) - 1, f);
        buf[n] = 0;
        fclose(f);
        chat = buf;
    }

    if (!chat || !chat[0]) {
        printf("用法:\n");
        printf("  chat_analysis_cli.exe --chat \"聊天记录\"\n");
        printf("  chat_analysis_cli.exe --file chat.txt\n");
        return 1;
    }

    ChatDiagnosis d;
    memset(&d, 0, sizeof(d));
    d.topic_drought_at = -1;
    strcpy(d.avoider, "none");
    strcpy(d.over_reacher, "none");
    chat_analyze(chat, &d);

    printf("===== 聊天诊断报告 =====\n");
    printf("消息数: 你=%d 对方=%d (失衡比 %.2f)\n", d.user_msgs, d.partner_msgs, d.imbalance);
    printf("总字数: 你=%d 对方=%d\n", d.user_total_len, d.partner_total_len);
    printf("回避者: %s | 过度索取: %s\n", d.avoider, d.over_reacher);
    printf("测试行为: %d次 | 吵架升级: %d次 | 连发: %d次\n", d.test_count, d.escalate_hits, d.burst_count);
    if (d.topic_drought_at >= 0)
        printf("话题枯竭起点: 第%d轮\n", d.topic_drought_at);
    printf("------------------------\n");
    printf("诊断: %s\n", d.core_verdict);
    printf("建议: %s\n", d.next_action);
    printf("可复制话术: \"%s\"\n", d.script_line);
    printf("========================\n");
    return 0;
}
