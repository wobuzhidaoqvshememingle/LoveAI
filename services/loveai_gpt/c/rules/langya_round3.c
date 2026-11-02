// langya_round3.c - 第四轮 8 个博弈论机制
#include <string.h>
#include <stdio.h>

// 25. nash_eq
void nash_position(char *mine, int minsz, char *theirs, int thsz, char *optimal, int opsz) {
    strcpy(mine, "warm");
    strcpy(theirs, "neutral");
    strcpy(optimal, "保持温暖");
}

// 26. path_dependency
void path_dependency_next(char *out, int outsz) {
    strcpy(out, "延续前3轮风格");
}

// 27. sunk_cost
int sunk_cost_index(void) { return 40; }

// 28. signal_invite
void signal_invite(const char *type, char *out, int outsz) {
    snprintf(out, outsz, "今晚要不要一起吃饭？");
}

// 29. commitment_mechanism
void commitment_mechanism(char *out, int outsz) {
    strcpy(out, "我先不找你了，你先冷静想想");
}

// 30. social_proof
void social_proof_hint(char *out, int outsz) {
    strcpy(out, "朋友都问我最近怎么这么开心");
}

// 31. incentive_design
void incentive_design(const char *goal, char *out, int outsz) {
    snprintf(out, outsz, "你陪我去的那个展览你不是也想看吗");
}

// 32. moral_hazard
void moral_hazard_boundary(char *out, int outsz) {
    strcpy(out, "不黏人/不卑微/有底线");
}
