// self_evolve.c - 策略自进化
#include "self_evolve.h"
#include <stdio.h>
#include <string.h>
#include <time.h>

#define MAX_STRAT 32
static struct { char name[32]; double weight; int hits; int total; } g[MAX_STRAT];
static int g_n = 0;

void self_evolve_log(const char *name, int accepted) {
    for (int i = 0; i < g_n; i++) {
        if (strcmp(g[i].name, name) == 0) {
            g[i].total++;
            if (accepted) { g[i].hits++; g[i].weight += 0.1; }
            else { g[i].weight -= 0.05; }
            if (g[i].weight < 0.1) g[i].weight = 0.1;
            // 写 jsonl
            FILE *f = fopen("memory/self_evolve.jsonl", "ab");
            if (f) {
                long ts = (long)time(NULL);
                fprintf(f, "{\"strategy\":\"%s\",\"accepted\":%d,\"weight\":%.2f,\"ts\":%ld}\n",
                    name, accepted, g[i].weight, ts);
                fclose(f);
            }
            return;
        }
    }
    if (g_n < MAX_STRAT) {
        strncpy(g[g_n].name, name, 31);
        g[g_n].weight = 1.0; g[g_n].hits = accepted; g[g_n].total = 1;
        g_n++;
    }
}

double self_evolve_weight(const char *name) {
    for (int i = 0; i < g_n; i++)
        if (strcmp(g[i].name, name) == 0) return g[i].weight;
    return 1.0;
}

void self_evolve_top(int n, char *out, int outsz) {
    out[0] = 0;
    int cnt = 0;
    for (int i = 0; i < g_n && cnt < n; i++) {
        char line[64];
        snprintf(line, sizeof(line), "%s(%.1f) ", g[i].name, g[i].weight);
        strncat(out, line, outsz - strlen(out) - 1);
        cnt++;
    }
}
