// pet_wechat_test.c - 桌宠微信桥接自测
#include <stdio.h>
#include <string.h>
#include "pet_persona.h"
#include "pet_wechat_bridge.h"

int main(void) {
    PetPersona pa; persona_init(&pa);
    printf("初始: activity=%.1f affinity=%d\n", pa.activity, pa.affinity);
    char bubble[128];
    pet_on_wechat_msg(&pa, "小美", "今晚吃什么呀", bubble, sizeof(bubble));
    printf("气泡: %s\n", bubble);
    printf("变化后: activity=%.1f affinity=%d\n", pa.activity, pa.affinity);
    return 0;
}
