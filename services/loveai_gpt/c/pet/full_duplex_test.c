// full_duplex_test.c - 全双工 4 模块测试
#include <stdio.h>
#include <string.h>
#include "interrupt_detect.h"
#include "async_worker.h"
#include "pet_trigger.h"
#include "pet_persona.h"

int main(void) {
    printf("=== Realtime-Venus 全双工 4 模块测试 ===\n\n");

    // 1. 打断识别
    printf("[1] interrupt_detect（10 条）\n");
    const char *inputs[] = {"嗯", "哦", "对", "好", "继续", "等等", "停一下", "我插一句", "我想说", "不是"};
    for (int i = 0; i < 10; i++) {
        InterruptResult r = interrupt_detect(inputs[i]);
        printf("    %s → %s\n", inputs[i], r.action);
    }

    // 2. 异步委托
    printf("\n[2] async_worker\n");
    async_submit("chat_analysis", "她今天有点奇怪");
    printf("    提交后台任务，主线程继续聊天...\n");
    const char *res = async_poll_result();
    printf("    结果插回: %s\n", res ? res : "(无)");

    // 3. 主动感知扩展（1小时无输入找话茬）
    printf("\n[3] pet_trigger 主动找话茬\n");
    PetTrigger tr; pet_trigger_init(&tr);
    long now = 1000000;
    pet_trigger_on_user_msg(&tr, "在", now);
    now += 3600;  // 1 小时无输入
    PetTriggerType t = pet_trigger_tick(&tr, now);
    printf("    1小时无输入触发=%d（TRIG_REST_REMIND=%d）\n", t, TRIG_REST_REMIND);
    const char *lines[] = {"在想什么呢？", "今天过得怎么样？", "要不要聊两句？"};
    printf("    找话茬模板: %s / %s / %s\n", lines[0], lines[1], lines[2]);

    // 4. 全双工（边说边听）
    printf("\n[4] 全双工 voice_speak_interruptible\n");
    printf("    （SAPI 播放时监听 stdin，用户说'等等'立刻 voice_stop）\n");
    printf("    接口已预留，实现见 pet_voice.c\n");

    return 0;
}
