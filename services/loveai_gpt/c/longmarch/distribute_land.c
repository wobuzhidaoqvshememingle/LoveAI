// longmarch/distribute_land.c - 打土豪分田地
#include <stdio.h>
int distribute_land_reward(int progress_pct) {
    printf("[distribute_land] 奖励落地: progress=%d%%\n", progress_pct);
    return progress_pct / 10;  // 每 10% 存一次经验
}
