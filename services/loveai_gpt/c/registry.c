// registry.c - 全局工具注册中心
#include "registry.h"
#include <string.h>
#include <stdio.h>

static RegEntry g_reg[REG_MAX];
static int g_reg_n = 0;

void registry_register(const char *name, registry_fn fn) {
    if (g_reg_n >= REG_MAX) { fprintf(stderr, "[registry] full\n"); return; }
    g_reg[g_reg_n].name = name;
    g_reg[g_reg_n].fn = fn;
    g_reg_n++;
}

registry_fn registry_get(const char *name) {
    for (int i = 0; i < g_reg_n; i++) {
        if (strcmp(g_reg[i].name, name) == 0) return g_reg[i].fn;
    }
    return NULL;
}

int registry_count(void) { return g_reg_n; }

void registry_dump(void) {
    printf("[registry] %d tools registered:\n", g_reg_n);
    for (int i = 0; i < g_reg_n; i++) {
        printf("  - %s\n", g_reg[i].name);
    }
}
