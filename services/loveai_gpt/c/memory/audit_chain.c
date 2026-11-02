/* memory/audit_chain.c — 可审计记忆链 L1原始/L2结论/L3综合
 * 每条 L2 结论都能反查 L1 原始证据（消息ID/文件/行号）
 * 写不出出处的结论不许存（fail-closed）
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAX_L1 4096
#define MAX_L2 1024

typedef struct {
    long msg_id;
    char raw[512];
    time_t ts;
} L1Evidence;

typedef struct {
    long id;
    char conclusion[256];
    long src_msg_id;   /* 反查 L1 */
    float confidence;  /* 0-1 */
    time_t ts;
} L2Conclusion;

static L1Evidence l1[MAX_L1];
static int l1_n = 0;
static L2Conclusion l2[MAX_L2];
static int l2_n = 0;

void audit_ingest(long msg_id, const char *raw) {
    if (l1_n >= MAX_L1) return;
    strncpy(l1[l1_n].raw, raw, 511);
    l1[l1_n].msg_id = msg_id;
    l1[l1_n].ts = time(NULL);
    l1_n++;
}

/* 写结论，必须带 src_msg_id；src=0 拒绝写（fail-closed） */
int audit_write_conclusion(long id, const char *conclusion,
                           long src_msg_id, float conf) {
    if (src_msg_id == 0) {
        fprintf(stderr, "[audit] 拒绝无出处结论: %s\n", conclusion);
        return -1;
    }
    /* 验证 src_msg_id 真存在于 L1 */
    int found = 0;
    for (int i = 0; i < l1_n; i++)
        if (l1[i].msg_id == src_msg_id) { found = 1; break; }
    if (!found) {
        fprintf(stderr, "[audit] 出处 %ld 不存在，拒绝写\n", src_msg_id);
        return -1;
    }
    if (l2_n >= MAX_L2) return -1;
    l2[l2_n].id = id;
    strncpy(l2[l2_n].conclusion, conclusion, 255);
    l2[l2_n].src_msg_id = src_msg_id;
    l2[l2_n].confidence = conf;
    l2[l2_n].ts = time(NULL);
    l2_n++;
    return 0;
}

/* 反查：给结论 ID，返回原始证据 */
const char *audit_trace(long conclusion_id) {
    for (int i = 0; i < l2_n; i++)
        if (l2[i].id == conclusion_id)
            for (int j = 0; j < l1_n; j++)
                if (l1[j].msg_id == l2[i].src_msg_id)
                    return l1[j].raw;
    return NULL;
}

#ifdef AUDIT_TEST
#include <assert.h>
int main(void) {
    audit_ingest(1001, "她回'哦'");
    audit_ingest(1002, "她2小时没回");
    assert(audit_write_conclusion(1, "她冷淡", 0, 0.5) == -1); /* 无出处拒绝 */
    assert(audit_write_conclusion(2, "她冷淡", 1001, 0.7) == 0);
    assert(strstr(audit_trace(2), "她回") != NULL);
    printf("[audit] OK: ingest=%d conclusions=%d\n", l1_n, l2_n);
    return 0;
}
#endif
