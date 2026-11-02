/* rules/risk_control.c — 量化交易风控+止损线
 * 止损线：追到一定程度对方还冷淡，自动止损
 * 仓位控制：主动联系频率不能超过阈值
 */
#include <stdio.h>

#define MAX_LOST_STREAK 4
#define MAX_CONTACT_PER_WEEK 5

static int lost_streak = 0;       /* 连续被冷次数 */
static int contacts_this_week = 0; /* 本周主动联系次数 */
static float relation_score = 0.5f;

void risk_reset(void) {
    lost_streak = 0;
    contacts_this_week = 0;
}

void risk_record_outcome(int was_warm) {
    if (was_warm) lost_streak = 0;
    else lost_streak++;
}

void risk_record_contact(void) { contacts_this_week++; }

/* 该不该止损（不继续投入） */
int risk_should_stop_loss(void) {
    return lost_streak >= MAX_LOST_STREAK;
}

/* 当前主动频率是否超标 */
int risk_position_overloaded(void) {
    return contacts_this_week > MAX_CONTACT_PER_WEEK;
}

/* 这周还能主动几次 */
int risk_room_left(void) {
    int r = MAX_CONTACT_PER_WEEK - contacts_this_week;
    return r > 0 ? r : 0;
}

const char *risk_advice(void) {
    if (risk_should_stop_loss())
        return "连续4次被冷，止损。别再主动了，停一周";
    if (risk_position_overloaded())
        return "这周主动太多了，停手等她找你";
    return "正常";
}

#ifdef RISK_TEST
int main(void) {
    for (int i = 0; i < 5; i++) {
        risk_record_outcome(0);
        printf("冷%d次: stop=%d advice=%s\n", i+1, risk_should_stop_loss(), risk_advice());
    }
    risk_reset();
    for (int i = 0; i < 6; i++) {
        risk_record_contact();
        printf("主动%d次: overload=%d room=%d\n", i+1, risk_position_overloaded(), risk_room_left());
    }
    return 0;
}
#endif
