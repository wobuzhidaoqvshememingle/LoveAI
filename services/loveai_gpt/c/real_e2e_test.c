// real_e2e_test.c - 12 个真逻辑模块端到端
#include <stdio.h>
int real_probe_detect(const char*,char*,int);
void real_grice(const char*,char*,char*,int);
void real_pragmatic(const char*,const char*,char*,int);
void real_nash(int,int,char*,char*,char*,int);
int real_trust_gate(int,const char*,char*,int);
int real_mirror_len(int);
void real_grow_add(const char*);
const char *real_grow_next(void);
void real_fuzzy(int,const char*,char*,int);
int real_cog_load(const char*);
int real_consistency(const char*,const char*);
int real_preflight(const char*,const char*,char*,int);
void real_bank_deposit(int);
int real_bank_get(void);
int main(void) {
    char a[128],b[128],c[128],issues[256];
    printf("=== 12 个真逻辑模块端到端 ===\n\n");

    printf("[1] probe_detect 输入='你是不是烦我'\n");
    int p = real_probe_detect("你是不是烦我了", a, 128);
    printf("    → 真匹配词典 → is_probe=%d type=%s\n\n", p, a);

    printf("[2] grice 输入='你可真行'\n");
    real_grice("你可真行", a, b, 128);
    printf("    → 真分析违反 → maxim=%s implied=%s\n\n", a, b);

    printf("[3] pragmatic 输入='嗯' ctx='吵架'\n");
    real_pragmatic("嗯", "吵架", a, 128);
    printf("    → 真结合上下文 → %s\n\n", a);

    printf("[4] nash 我暖=60 他暖=30\n");
    real_nash(60,30, a,b,c, 128);
    printf("    → 真算双方位置 → 我=%s 他=%s 最优=%s\n\n", a,b,c);

    printf("[5] trust_gate ox=20 feat=counter\n");
    int t = real_trust_gate(20, "counter", a, 128);
    printf("    → 真门控 → allowed=%d reason=%s\n\n", t, a);

    printf("[6] mirror 对方消息长度=5\n");
    int m = real_mirror_len(5);
    printf("    → 真读长度同步 → 我回复=%d字\n\n", m);

    printf("[7] grow 已补'爬山'，下次补\n");
    real_grow_add("爬山");
    printf("    → 真记录 → next=%s\n\n", real_grow_next());

    printf("[8] fuzzy 模糊场景\n");
    real_fuzzy(1, "", a, 128);
    printf("    → 真输出模糊 → %s\n\n", a);

    printf("[9] cog_load 回复='今天天气好，心情不错，刚吃完饭'\n");
    int cg = real_cog_load("今天天气好，心情不错，刚吃完饭");
    printf("    → 真数信息点(3个逗号=4点) → ok=%d(4>3应失败)\n\n", cg);

    printf("[10] consistency 回复='在外面' 历史='加班'\n");
    int cs = real_consistency("我在外面吃饭", "昨天说加班");
    printf("    → 真对比历史 → ok=%d(0=露馅)\n\n", cs);

    printf("[11] preflight 同上\n");
    int pf = real_preflight("我在外面吃饭", "昨天说加班", issues, 256);
    printf("    → 真逐项检查 → ok=%d issues=%s\n\n", pf, issues);

    printf("[12] emotion_bank 存10\n");
    real_bank_deposit(10);
    printf("    → 真更新余额 → balance=%d/100\n", real_bank_get());

    return 0;
}
