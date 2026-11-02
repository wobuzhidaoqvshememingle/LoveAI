// langya_round3_test.c
#include <stdio.h>
void nash_position(char*,int,char*,int,char*,int);
void path_dependency_next(char*,int);
int sunk_cost_index(void);
void signal_invite(const char*,char*,int);
void commitment_mechanism(char*,int);
void social_proof_hint(char*,int);
void incentive_design(const char*,char*,int);
void moral_hazard_boundary(char*,int);
int main(void) {
    char m1[64],m2[64],m3[64],buf[128];
    printf("=== 第四轮 8 个博弈论机制测试 ===\n\n");
    printf("[25] nash: "); nash_position(m1,64,m2,64,m3,64); printf("我=%s 对方=%s 最优=%s\n",m1,m2,m3);
    printf("[26] path_dep: "); path_dependency_next(buf,128); printf("%s\n",buf);
    printf("[27] sunk_cost: %d/100\n", sunk_cost_index());
    printf("[28] signal: "); signal_invite("吃饭",buf,128); printf("%s\n",buf);
    printf("[29] commit: "); commitment_mechanism(buf,128); printf("%s\n",buf);
    printf("[30] social_proof: "); social_proof_hint(buf,128); printf("%s\n",buf);
    printf("[31] incentive: "); incentive_design("展览",buf,128); printf("%s\n",buf);
    printf("[32] moral_hazard: "); moral_hazard_boundary(buf,128); printf("%s\n",buf);
    return 0;
}
