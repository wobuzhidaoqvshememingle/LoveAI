// langya_round7.c - 第八轮 8 个冷门学科机制
#include <string.h>
#include <stdio.h>
void spatial_distance_adjust(int cur, char *out, int sz) {
    strcpy(out, cur < 30 ? "close" : (cur > 80 ? "retreat" : "hold"));
}
int rhythm_sync(int theirs) { return theirs; }
void heat_control(const char *sit, char *out, int sz) { strcpy(out, "warm"); }
void navigation_update(const char *t, const char *r, const char *f, char *out, int sz) {
    snprintf(out, sz, "目标:%s 规则:%s 反馈:%s", t, r, f);
}
void orbit_predict(char *out, int sz) { strcpy(out, "下一步可能冷淡"); }
int progressive_unlock(int lv, const char *feat) { return lv >= 50 ? 1 : 0; }
int suspense_delay(void) { return 60; }
void garden_care_advice(char *out, int sz) { strcpy(out, "间隔2天再主动"); }
