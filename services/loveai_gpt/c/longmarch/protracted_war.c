// longmarch/protracted_war.c - 论持久战
#include <stdio.h>
const char* protracted_war_stage(int step) {
    if (step < 5000) return "防御";
    if (step < 10000) return "相持";
    return "反攻";
}
