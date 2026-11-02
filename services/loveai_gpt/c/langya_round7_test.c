// langya_round7_test.c
#include <stdio.h>
void spatial_distance_adjust(int,char*,int);
int rhythm_sync(int);
void heat_control(const char*,char*,int);
void navigation_update(const char*,const char*,const char*,char*,int);
void orbit_predict(char*,int);
int progressive_unlock(int,const char*);
int suspense_delay(void);
void garden_care_advice(char*,int);
int main(void) {
    char buf[128];
    printf("=== 第八轮 8 个冷门学科机制测试 ===\n\n");
    printf("[57] spatial(dist=20): "); spatial_distance_adjust(20,buf,128); printf("%s\n",buf);
    printf("[58] rhythm_sync(their=60): my=%d秒\n", rhythm_sync(60));
    printf("[59] heat: "); heat_control("吵架后",buf,128); printf("%s\n",buf);
    printf("[60] nav: "); navigation_update("在一起","真诚","对方好",buf,128); printf("%s\n",buf);
    printf("[61] orbit: "); orbit_predict(buf,128); printf("%s\n",buf);
    printf("[62] progressive(lv=60,invite): unlocked=%d\n", progressive_unlock(60,"invite"));
    printf("[63] suspense_delay: %d秒\n", suspense_delay());
    printf("[64] garden: "); garden_care_advice(buf,128); printf("%s\n",buf);
    return 0;
}
