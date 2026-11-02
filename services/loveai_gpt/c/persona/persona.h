// persona.h - 人格画像模块（预留接口，未实现）
#ifndef LOVEAI_PERSONA_H
#define LOVEAI_PERSONA_H

typedef struct {
    char name[64];
    int attachment_style;  // 0=safe,1=anxious,2=avoidant
    float warmth;
    float dominance;
} PersonaProfile;

// 预留：加载人格画像
PersonaProfile persona_load(const char *path);

#endif
