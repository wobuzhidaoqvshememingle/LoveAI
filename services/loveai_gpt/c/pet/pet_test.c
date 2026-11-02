// pet_test.c - 桌宠模块自测
#include <stdio.h>
#include <string.h>
#include "pet_trigger.h"
#include "pet_persona.h"

static int pass = 0, fail = 0;
#define CHECK(c, n) do { if(c){pass++;printf("  PASS: %s\n",n);}else{fail++;printf("  FAIL: %s\n",n);} } while(0)

int main(void) {
    printf("=== 桌宠模块自测 ===\n\n");

    PetTrigger tr; PetPersona pa;
    pet_trigger_init(&tr); persona_init(&pa);
    printf("初始: mood=%d affinity=%d activity=%.1f 称呼=%s 语气=%s\n",
        pa.mood, pa.affinity, pa.activity, persona_address(&pa), persona_tone_hint(&pa));

    long now = 1000000;

    // 场景1: 聊感情 → 5分钟无输入 → 追问
    printf("\n[1] 聊感情+5分钟无输入\n");
    pet_trigger_on_user_msg(&tr, "我和她分手了好难过", now);
    persona_on_user_msg(&pa, "我和她分手了好难过");
    now += 310;  // 5分10秒
    PetTriggerType t1 = pet_trigger_tick(&tr, now);
    CHECK(t1 == TRIG_FOLLOWUP, "5分钟无输入→追问");
    printf("  触发=%d 语气=%s\n", t1, persona_tone_hint(&pa));
    pet_trigger_mark_spoke(&tr, now);

    // 场景2: 刚开口过，1分钟后再 tick → 最小间隔拦截
    printf("\n[2] 最小开口间隔5分钟\n");
    now += 60;
    PetTriggerType t2 = pet_trigger_tick(&tr, now);
    CHECK(t2 == TRIG_NONE, "1分钟后不重复开口");

    // 场景3: 用户输入负面词 → 安静模式
    printf("\n[3] 用户说 好累算了\n");
    pet_trigger_on_user_msg(&tr, "好累，算了", now);
    persona_on_user_msg(&pa, "好累，算了");
    CHECK(pa.activity == 0.0f, "负面词→activity=0 安静");
    CHECK(strcmp(persona_tone_hint(&pa), "闭嘴") == 0, "语气=闭嘴");

    // 场景4: 用户说"别吵" → 锁死
    printf("\n[4] 用户说 别吵\n");
    pet_trigger_on_user_msg(&tr, "别吵", now);
    now += 400;  // 又过了6分钟多
    PetTriggerType t4 = pet_trigger_tick(&tr, now);
    CHECK(t4 == TRIG_NONE, "说别吵后锁死，即使过了5分钟");

    // 场景5: 用户主动说话 → 解锁
    printf("\n[5] 用户主动说话解锁\n");
    pet_trigger_on_user_msg(&tr, "在吗", now);
    now += 310;
    PetTriggerType t5 = pet_trigger_tick(&tr, now);
    printf("  解锁后触发=%d\n", t5);

    // persona 变化
    printf("\n[persona 变化]\n");
    persona_on_agree(&pa);
    printf("  采纳建议后 mood=%d\n", pa.mood);
    persona_on_disagree(&pa);
    printf("  否定后 mood=%d\n", pa.mood);
    persona_on_interact(&pa); persona_on_interact(&pa);
    printf("  互动2次后 affinity=%d\n", pa.affinity);

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
