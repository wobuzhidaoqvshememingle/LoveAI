// prove_understanding.c
#include "prove_understanding.h"
#include <string.h>
#include <stdio.h>
void prove_understanding(const char *msg, char *echo, int echosz) {
    if (!msg) { strcpy(echo, "你是想说xxx对吗？"); return; }
    // 简化：把对方话复述回来
    snprintf(echo, echosz, "你的意思是「%s」，对吗？", msg);
}
