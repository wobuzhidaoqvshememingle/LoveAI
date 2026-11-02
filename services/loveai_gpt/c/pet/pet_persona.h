// pet_persona.h - 桌宠人格状态机
#ifndef LOVEAI_PET_PERSONA_H
#define LOVEAI_PET_PERSONA_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int mood;         // -100 ~ 100
    int affinity;     // 0 ~ 100
    float activity;   // 0 ~ 1
} PetPersona;

void persona_init(PetPersona *p);

// 用户采纳建议 +5；否定 -5
void persona_on_agree(PetPersona *p);
void persona_on_disagree(PetPersona *p);

// 每次互动 +0.5 affinity
void persona_on_interact(PetPersona *p);

// 时间衰减：每小时 mood -1（向0回归）
void persona_time_tick(PetPersona *p, int elapsed_minutes);

// 根据用户输入语气调整 activity
void persona_on_user_msg(PetPersona *p, const char *msg);

// 返回当前语气建议："严肃"/"轻松"/"闭嘴"
const char *persona_tone_hint(const PetPersona *p);

// 称呼：affinity>30 "老哥"，>60 亲昵称
const char *persona_address(const PetPersona *p);

#ifdef __cplusplus
}
#endif

#endif
