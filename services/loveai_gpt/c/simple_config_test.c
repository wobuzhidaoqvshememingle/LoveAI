// simple_config_test.c - 加载 config 体系测试
#include <stdio.h>
static int load(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { printf("  FAIL: %s\n", path); return 0; }
    char buf[256]; int n = fread(buf, 1, 255, f); buf[n]=0; fclose(f);
    printf("  OK: %s (%d bytes, head: %.40s...)\n", path, n, buf);
    return 1;
}
int main(void) {
    printf("=== config 体系加载测试 ===\n");
    int ok = 0;
    ok += load("config/loveai_style.md");
    ok += load("config/anti_ai_rules.md");
    ok += load("config/core/character_profile.md");
    ok += load("config/core/relationship_boundary.md");
    ok += load("config/core/trigger_conditions.md");
    printf("\n%d/5 文件加载成功\n", ok);
    return ok < 5 ? 1 : 0;
}
