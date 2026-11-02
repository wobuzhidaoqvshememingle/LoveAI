// anchoring.c
#include "anchoring.h"
#include <string.h>
#include <stdio.h>
Anchoring anchoring_score(const char *reply) {
    Anchoring r; memset(&r, 0, sizeof(r));
    if (!reply) { r.score = 1; strcpy(r.advice,"空回复=最差锚定"); return r; }
    size_t len = strlen(reply);
    if (len <= 6) {
        r.score = 1;
        strcpy(r.advice, "第一条回复太短（单字），锚定后续越来越差。第一句要给点内容。");
    } else if (len < 30) {
        r.score = 3;
        strcpy(r.advice, "中等长度，合格");
    } else {
        r.score = 5;
        strcpy(r.advice, "内容充实，好锚定");
    }
    return r;
}
