// langya_round5.c - 第六轮 8 个语言学/认知科学机制
#include <string.h>
#include <stdio.h>

void frame_loss_or_gain(char *loss, char *gain, char *rec, int sz) {
    snprintf(loss, sz, "不这样做你会后悔");
    snprintf(gain, sz, "这样做你会更好");
    strcpy(rec, loss);
}
int cognitive_load_check(const char *reply) {
    if (strlen(reply) > 60) return 0;
    return 1;
}
void grice_violation(const char *msg, char *maxim, char *implied, int sz) {
    strcpy(maxim, "质准则");
    strcpy(implied, strstr(msg,"你可真行") ? "反话嘲讽" : "反话");
}
void speech_act_classify(const char *msg, char *act, int *binding) {
    if (strstr(msg,"在一起")) { strcpy(act,"宣告"); *binding=1; }
    else { strcpy(act,"陈述"); *binding=0; }
}
void pragmatic_interpret(const char *msg, const char *ctx, char *out, int sz) {
    snprintf(out, sz, "（上下文:%s）%s", ctx, msg);
}
void confirmation_hint(char *out, int sz) { strcpy(out, "你看我是不是还挺靠谱的"); }
int common_ground_get(void) { return 20; }
