// lazy_loader.c - 懒加载骨架（Windows 用 MapViewOfFile，这里先 fopen 占位）
#include "lazy_loader.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static LazyModule g_registry[16];
static int g_n = 0;
static int g_resident_kb = 0;  // 基础层常驻

void lazy_init(void) {
    g_n = 0;
    // 注册可懒加载模块（实际 .mmap 文件由训练后导出）
    struct { const char *name; const char *path; int size; } mods[] = {
        {"counter",    "c/counter/counter.mmap",    8192},
        {"ex_recovery","c/ex/ex_recovery.mmap",     6144},
        {"emotion",    "c/rules/emotion.mmap",      4096},
        {"gottman",    "c/rules/gottman.mmap",      2048},
        {"oxytocin",   "c/rules/oxytocin.mmap",     2048},
    };
    for (int i = 0; i < (int)(sizeof(mods)/sizeof(mods[0])); i++) {
        g_registry[g_n].name = mods[i].name;
        g_registry[g_n].path = mods[i].path;
        g_registry[g_n].size = mods[i].size;
        g_registry[g_n].loaded = 0;
        g_registry[g_n].map = NULL;
        g_n++;
    }
    // 基础层常驻：BPE词表+FSM+对话头，估算 ~2.5MB
    g_resident_kb = 2560;
}

void *lazy_load(const char *name) {
    for (int i = 0; i < g_n; i++) {
        if (strcmp(g_registry[i].name, name) == 0) {
            if (g_registry[i].loaded) return g_registry[i].map;
            // 占位：实际用 mmap/MapViewOfFile
            g_registry[i].map = malloc(g_registry[i].size);
            g_registry[i].loaded = 1;
            fprintf(stderr, "[lazy] loaded %s (%d bytes)\n", name, g_registry[i].size);
            return g_registry[i].map;
        }
    }
    return NULL;
}

void lazy_unload(const char *name) {
    for (int i = 0; i < g_n; i++) {
        if (strcmp(g_registry[i].name, name) == 0 && g_registry[i].loaded) {
            free(g_registry[i].map);
            g_registry[i].map = NULL;
            g_registry[i].loaded = 0;
            fprintf(stderr, "[lazy] unloaded %s\n", name);
            return;
        }
    }
}

void lazy_status(char *buf, int bufsz) {
    int pending = 0;
    for (int i = 0; i < g_n; i++) if (!g_registry[i].loaded) pending++;
    snprintf(buf, bufsz, "常驻内存 %d KB，待加载模块 %d 个", g_resident_kb, pending);
}

int lazy_resident_kb(void) { return g_resident_kb; }
