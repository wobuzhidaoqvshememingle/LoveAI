// longmarch/zunyi_meeting.c - 遵义会议
#include <stdio.h>
const char* zunyi_review(const char *task, int result_ok) {
    printf("[zunyi] %s -> %s\n", task, result_ok ? "保持" : "重规划");
    return result_ok ? "keep" : "replan";
}
