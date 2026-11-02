/* four_layer.c - 四层记忆 + 神经元衰减实现（落库批次一 / 项目9）
 * 与 memory.c / memory_compress.c 并存，不删除原函数，扩展记忆体系。
 * 持久化格式：长期层 jsonl 每行一条全字段；沉睡层 jsonl 每行一条最小单元。
 */
#include "four_layer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

/* ---------- 内部工具 ---------- */

/* JSON 字符串转义（对齐 memory.c 的 json_escape 范式） */
static void json_escape(const char *in, char *out, int out_sz) {
    int j = 0;
    for (int i = 0; in[i] && j < out_sz - 2; i++) {
        char c = in[i];
        if (c == '"' || c == '\\') { out[j++] = '\\'; out[j++] = c; }
        else if (c == '\n') { out[j++] = '\\'; out[j++] = 'n'; }
        else if (c == '\r') { out[j++] = '\\'; out[j++] = 'r'; }
        else out[j++] = c;
    }
    out[j] = 0;
}

/* 保护清单：这些内容绝不压缩、绝不沉睡（与 memory_compress.c 保持一致） */
static int mem_is_protected(const char *text) {
    if (!text) return 0;
    if (strstr(text, "用户原始需求")) return 1;
    if (strstr(text, "第一条消息")) return 1;
    if (strstr(text, "weights_c.bin")) return 1;
    if (strstr(text, "待办")) return 1;
    return 0;
}

/* lambda 按类型分级：事实/承诺慢衰减，情绪最快 */
static float lambda_for_type(MemType type) {
    switch (type) {
        case MEM_L1_FACT:  return 0.002f; /* 最慢 */
        case MEM_L3_FACT:  return 0.004f;
        case MEM_PROMISE:  return 0.002f; /* 承诺关系最小 */
        case MEM_L4_REL:   return 0.006f; /* 关系记忆 */
        case MEM_PREF:     return 0.008f;
        case MEM_EVENT:    return 0.010f;
        case MEM_SYSTEM:   return 0.010f;
        case MEM_EMOTION:  return 0.020f; /* 最快衰减 */
        default:           return 0.008f;
    }
}

/* 确保文件所在目录存在（Windows） */
static void ensure_dir(const char *path) {
    char dir[512];
    strncpy(dir, path, sizeof(dir) - 1);
    dir[sizeof(dir) - 1] = 0;
    char *slash = strrchr(dir, '\\');
    if (slash) *slash = 0;
    if (slash && dir[0]) {
        char cmd[1100];
        snprintf(cmd, sizeof(cmd), "if not exist \"%s\" mkdir \"%s\"", dir, dir);
        system(cmd);
    }
}

/* ---------- 持久化 ---------- */

/* 长期层：追加一条全字段 jsonl */
static int long_append(MemStore *s, const MemEntry *e) {
    ensure_dir(s->long_path);
    FILE *f = fopen(s->long_path, "ab");
    if (!f) return -1;
    char cm_esc[256];
    char rf_esc[80];
    json_escape(e->content_min[0] ? e->content_min : "", cm_esc, sizeof(cm_esc));
    json_escape(e->ref_id, rf_esc, sizeof(rf_esc));
    fprintf(f, "{\"id\":%llu,\"type\":%d,\"layer\":%d,\"importance\":%.4f,"
               "\"strength\":%.4f,\"created_at\":%lld,\"last_recall\":%lld,"
               "\"recall_count\":%u,\"ref_id\":\"%s\",\"content_min\":\"%s\"}\n",
            (unsigned long long)e->id, (int)e->type, (int)e->layer,
            (double)e->importance, (double)e->strength,
            (long long)e->created_at, (long long)e->last_recall,
            (unsigned)e->recall_count, rf_esc, cm_esc);
    fclose(f);
    return 0;
}

/* 沉睡层：只写最小单元 keyword(=content_min)+last_recall+strength+ref_id */
static int sleep_append(MemStore *s, const MemEntry *e) {
    ensure_dir(s->sleep_path);
    FILE *f = fopen(s->sleep_path, "ab");
    if (!f) return -1;
    char cm_esc[256];
    char rf_esc[80];
    json_escape(e->content_min[0] ? e->content_min : "未命名记忆", cm_esc, sizeof(cm_esc));
    json_escape(e->ref_id, rf_esc, sizeof(rf_esc));
    fprintf(f, "{\"keyword\":\"%s\",\"last_recall\":%lld,\"strength\":%.4f,"
               "\"ref_id\":\"%s\",\"importance\":%.4f}\n",
            cm_esc, (long long)e->last_recall, (double)e->strength, rf_esc,
            (double)e->importance);
    fclose(f);
    return 0;
}

/* 全量重写沉睡库（唤醒移除 / 瘦身用） */
static int sleep_rewrite(MemStore *s, const char *keep_keyword) {
    FILE *in = fopen(s->sleep_path, "rb");
    if (!in) return 0;
    char line[1024];
    char tmp[600];
    snprintf(tmp, sizeof(tmp), "%s.tmp", s->sleep_path);
    FILE *out = fopen(tmp, "wb");
    if (!out) { fclose(in); return -1; }
    while (fgets(line, sizeof(line), in)) {
        char *p = strstr(line, "\"keyword\":\"");
        if (!p || !keep_keyword || strstr(line, keep_keyword) == NULL) {
            fputs(line, out); /* 保留（或非 json 行原样保留） */
        }
        /* keep_keyword 命中则该条被移除（唤醒出库） */
    }
    fclose(in);
    fclose(out);
    if (remove(s->sleep_path) != 0) {
        /* Windows 下旧文件可能被锁，直接改名覆盖 */
        remove(tmp);
        return -1;
    }
    if (rename(tmp, s->sleep_path) != 0) {
        FILE *dst = fopen(s->sleep_path, "wb");
        if (dst) {
            FILE *t2 = fopen(tmp, "rb");
            if (t2) {
                char buf[2048];
                size_t r;
                while ((r = fread(buf, 1, sizeof(buf), t2)) > 0) fwrite(buf, 1, r, dst);
                fclose(t2);
            }
            fclose(dst);
        }
        remove(tmp);
    }
    return 0;
}

/* ---------- API ---------- */

int mem_init(MemStore *s, const char *long_path, const char *sleep_path) {
    if (!s || !long_path || !sleep_path) return -1;
    memset(s, 0, sizeof(*s));
    strncpy(s->long_path, long_path, sizeof(s->long_path) - 1);
    strncpy(s->sleep_path, sleep_path, sizeof(s->sleep_path) - 1);
    s->next_id = 1;
    ensure_dir(long_path);
    ensure_dir(sleep_path);
    /* 从长期文件恢复 next_id（避免重启后 id 复用） */
    FILE *f = fopen(long_path, "rb");
    if (f) {
        char line[1024];
        while (fgets(line, sizeof(line), f)) {
            char *p = strstr(line, "\"id\":");
            if (p) {
                uint64_t v = (uint64_t)strtoull(p + 5, NULL, 10);
                if (v >= s->next_id) s->next_id = v + 1;
            }
        }
        fclose(f);
    }
    return 0;
}

int mem_ingest(MemStore *s, const char *text, MemType type, float importance) {
    if (!s || !text) return -1;
    if (importance < 0.0f) importance = 0.0f;
    if (importance > 1.0f) importance = 1.0f;

    MemEntry e;
    memset(&e, 0, sizeof(e));
    e.id = s->next_id++;
    e.type = type;
    e.layer = LAYER_SHORT;      /* 写入短期（上下文→会话内，逐层晋升） */
    e.importance = importance;
    e.strength = importance;
    e.created_at = (int64_t)time(NULL);
    e.last_recall = e.created_at;
    e.recall_count = 0;
    snprintf(e.content_min, sizeof(e.content_min), "%.64s", text); /* 初始即含关键词 */

    /* 短期数组满则最旧的先落长期 */
    if (s->short_n >= MEM_MAX_SHORT) {
        long_append(s, &s->short_term[0]);
        memmove(&s->short_term[0], &s->short_term[1],
                (s->short_n - 1) * sizeof(MemEntry));
        s->short_n--;
    }
    s->short_term[s->short_n++] = e;
    /* 短期即落一份到长期 jsonl（保证重启后仍在；真正的向量库在 python 侧） */
    long_append(s, &e);
    return 0;
}

int mem_recall(MemStore *s, const char *query, int top_k, MemEntry **out, int *n) {
    if (!s || !query || !out || !n) return -1;
    *out = NULL;
    *n = 0;
    if (top_k <= 0) top_k = 5;

    /* 候选：短期数组 + 长期 jsonl 全扫 */
    MemEntry cand[MEM_MAX_SHORT + 256];
    int cn = 0;
    for (int i = 0; i < s->short_n; i++) {
        if (strstr(s->short_term[i].content_min, query)) {
            cand[cn++] = s->short_term[i];
        }
    }
    FILE *f = fopen(s->long_path, "rb");
    if (f) {
        char line[1024];
        while (fgets(line, sizeof(line), f) && cn < (int)(sizeof(cand)/sizeof(cand[0]))) {
            char *p = strstr(line, "\"content_min\":\"");
            if (!p) continue;
            p += 15;
            char *e = strchr(p, '"');
            if (!e) continue;
            *e = 0;
            int hit = (strstr(p, query) != NULL);
            if (!hit) { *e = '"'; continue; }
            /* 解析成条目（只取召回排序所需字段）；
             * 注意：*e 恢复放在 content 拷贝之后，否则结束引号会被拷进 content_min */
            MemEntry m;
            memset(&m, 0, sizeof(m));
            char *ip = strstr(line, "\"id\":");
            if (ip) m.id = (uint64_t)strtoull(ip + 5, NULL, 10);
            ip = strstr(line, "\"type\":");
            if (ip) m.type = (MemType)atoi(ip + 7);
            ip = strstr(line, "\"strength\":");
            if (ip) m.strength = (float)atof(ip + 11);
            ip = strstr(line, "\"last_recall\":");
            if (ip) m.last_recall = (int64_t)strtoll(ip + 14, NULL, 10);
            strncpy(m.content_min, p, sizeof(m.content_min) - 1);
            *e = '"';
            cand[cn++] = m;
        }
        fclose(f);
    }
    if (cn == 0) return 0;

    /* 排序：分数 = strength + 最近度（新近 +0.3，用 last_recall 近似） */
    int64_t now = (int64_t)time(NULL);
    for (int i = 0; i < cn - 1; i++) {
        for (int j = i + 1; j < cn; j++) {
            float si = cand[i].strength + (now - cand[i].last_recall < 86400 ? 0.3f : 0.0f);
            float sj = cand[j].strength + (now - cand[j].last_recall < 86400 ? 0.3f : 0.0f);
            if (sj > si) {
                MemEntry t = cand[i]; cand[i] = cand[j]; cand[j] = t;
            }
        }
    }
    if (cn > top_k) cn = top_k;
    MemEntry *res = (MemEntry *)malloc(cn * sizeof(MemEntry));
    if (!res) return -1;
    memcpy(res, cand, cn * sizeof(MemEntry));
    *out = res;
    *n = cn;
    return 0;
}

int mem_decay_tick(MemStore *s, int64_t now_days) {
    if (!s) return -1;
    int64_t now_sec = now_days * 86400;
    int moved_to_sleep = 0;

    for (int i = 0; i < s->short_n; i++) {
        MemEntry *e = &s->short_term[i];
        if (mem_is_protected(e->content_min)) continue; /* 保护内容不衰减 */

        float lambda = lambda_for_type(e->type);
        int64_t days = (now_sec - e->last_recall) / 86400;
        if (days < 0) days = 0;
        /* 唤醒重置衰减周期：只要近期被召回过就按 last_recall 起算 */
        float s_new = e->importance * (float)exp(-lambda * (double)days)
                      * (1.0f + (float)e->recall_count * 0.2f);
        e->strength = s_new;

        if (s_new < 0.01f) {
            /* 沉入沉睡冷库 */
            e->layer = LAYER_SLEEP;
            if (!e->content_min[0]) snprintf(e->content_min, sizeof(e->content_min), "记忆%llu", (unsigned long long)e->id);
            sleep_append(s, e);
            moved_to_sleep++;
        } else if (s_new < 0.05f) {
            /* 压缩：留前 16 字节关键词 + 短尾注（显式长度控制防截断警告） */
            char keep[17];
            char tail[40];
            snprintf(tail, sizeof(tail), "…#%llu", (unsigned long long)e->id);
            strncpy(keep, e->content_min, 16);
            keep[16] = 0;
            size_t tl = strlen(tail);
            if (tl > sizeof(e->content_min) - 17) tl = sizeof(e->content_min) - 17;
            memcpy(e->content_min, keep, 17);
            memcpy(e->content_min + 16, tail, tl);
            e->content_min[16 + tl] = 0;
        }
    }
    return moved_to_sleep;
}

int mem_awaken(MemStore *s, const char *keyword) {
    if (!s || !keyword) return 0;
    FILE *f = fopen(s->sleep_path, "rb");
    if (!f) return 0;
    char line[1024];
    int found = 0;
    int64_t now = (int64_t)time(NULL);
    while (fgets(line, sizeof(line), f)) {
        char *p = strstr(line, "\"keyword\":\"");
        if (!p) continue;
        p += 11;
        char *e = strchr(p, '"');
        if (!e) continue;
        *e = 0;
        int hit = (strstr(p, keyword) != NULL);
        *e = '"';
        if (!hit) continue;
        found = 1;
        /* 重建条目回提长期层 */
        MemEntry m;
        memset(&m, 0, sizeof(m));
        m.id = s->next_id++;
        m.type = MEM_L4_REL; /* 唤醒记忆归入关系记忆默认类，可按需改 */
        m.layer = LAYER_LONG;
        m.importance = 1.0f;
        m.strength = 1.0f;      /* 唤醒重置衰减周期：全强度回提 */
        m.created_at = now;
        m.last_recall = now;
        m.recall_count = 0;
        char *ip = strstr(line, "\"ref_id\":\"");
        if (ip) {
            ip += 10;
            char *ie = strchr(ip, '"');
            if (ie) { *ie = 0; strncpy(m.ref_id, ip, sizeof(m.ref_id) - 1); *ie = '"'; }
        }
        strncpy(m.content_min, keyword, sizeof(m.content_min) - 1);
        long_append(s, &m);
        break;
    }
    fclose(f);
    if (found) {
        /* 从沉睡库移除该条 */
        sleep_rewrite(s, keyword);
    }
    return found;
}

int mem_prune_sleep(MemStore *s) {
    if (!s) return -1;
    /* 全量重写一遍即只保留原有字段（最小单元本就是 keyword+last_recall+strength+ref_id+importance） */
    return sleep_rewrite(s, NULL);
}
