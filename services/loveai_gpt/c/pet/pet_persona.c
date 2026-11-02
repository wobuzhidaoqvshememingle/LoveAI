// pet_persona.c
#include "pet_persona.h"
#include <string.h>

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

void persona_init(PetPersona *p) {
    p->mood = 0; p->affinity = 10; p->activity = 0.5f;
}

void persona_on_agree(PetPersona *p) { p->mood += 5; if (p->mood > 100) p->mood = 100; }
void persona_on_disagree(PetPersona *p) { p->mood -= 5; if (p->mood < -100) p->mood = -100; }
void persona_on_interact(PetPersona *p) {
    p->affinity += 1; if (p->affinity > 100) p->affinity = 100;
}
void persona_time_tick(PetPersona *p, int min) {
    // 每小时 mood -1
    int decay = min / 60;
    if (p->mood > 0) p->mood -= decay; else p->mood += decay;
    if (p->mood > 100) p->mood = 100; if (p->mood < -100) p->mood = -100;
}

void persona_on_user_msg(PetPersona *p, const char *msg) {
    if (!msg) return;
    // 负面词 → 安静
    if (contains(msg, "烦") || contains(msg, "累") || contains(msg, "算了") ||
        contains(msg, "唉") || contains(msg, "没劲") || contains(msg, "别吵")) {
        p->activity = 0.0f;
    } else if (contains(msg, "哈哈") || contains(msg, "嘻嘻") || contains(msg, "开心")) {
        p->activity = 1.0f;
    } else {
        p->activity = 0.5f;
    }
}

const char *persona_tone_hint(const PetPersona *p) {
    if (p->activity <= 0.05f) return "闭嘴";
    if (p->mood < -30) return "严肃";
    return "轻松";
}

const char *persona_address(const PetPersona *p) {
    if (p->affinity > 60) return "哥";
    if (p->affinity > 30) return "老哥";
    return "喂";
}
