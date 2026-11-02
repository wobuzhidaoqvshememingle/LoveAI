// langya_round2_test.c - 16 个新模块测试
#include <stdio.h>
#include <string.h>
// 声明 langya_round2.c 里的函数
void state_table_assert(const char*, const char*);
int state_table_check(const char*);
void probe_active_generate(char*, int);
void character_grow_add(const char*);
const char *character_grow_next_topic(void);
void avoid_paradox_reply(const char*, char*, int);
const char *backup_pool_get(const char*, int);
int push_pull_rhythm_allowed(const char*);
void emotion_bank_auto_action(char*, int, int);
int option_value_use(void);
void fuzzy_reply(const char*, char*, int);

int main(void) {
    char buf[128];
    printf("=== 琅琊第二三轮 16 点测试 ===\n\n");

    printf("[9] state_table\n");
    state_table_assert("job", "程序员");
    printf("    check('我是程序员')=%d\n", state_table_check("我是程序员"));

    printf("\n[11] probe_active\n");
    probe_active_generate(buf, sizeof(buf));
    printf("    %s\n", buf);

    printf("\n[12] character_grow\n");
    character_grow_add("喜欢爬山");
    printf("    下次补: %s\n", character_grow_next_topic());

    printf("\n[13] avoid_paradox\n");
    avoid_paradox_reply("你以前谈过几个", buf, sizeof(buf));
    printf("    %s\n", buf);

    printf("\n[14] backup_pool\n");
    printf("    A=%s\n", backup_pool_get("吵架", 0));
    printf("    B=%s\n", backup_pool_get("吵架", 1));

    printf("\n[15] push_pull_rhythm\n");
    printf("    push allowed=%d pull allowed=%d\n",
        push_pull_rhythm_allowed("push"), push_pull_rhythm_allowed("pull"));

    printf("\n[19] emotion_bank_auto\n");
    emotion_bank_auto_action(buf, sizeof(buf), 20); printf("    bank=20 → %s\n", buf);
    emotion_bank_auto_action(buf, sizeof(buf), 80); printf("    bank=80 → %s\n", buf);

    printf("\n[22] option_value\n");
    printf("    用底牌=%d\n", option_value_use());

    printf("\n[23] fuzzy_reply\n");
    fuzzy_reply("你到底喜不喜欢我", buf, sizeof(buf));
    printf("    %s\n", buf);

    printf("\n[10/16/17/18/20/21/24] 已有模块扩展（见各 .c 注释）\n");
    return 0;
}
