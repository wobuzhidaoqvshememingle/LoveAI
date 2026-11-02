// voice_test.c - TTS 测试：三种语气各读一句
#include <stdio.h>
#include "pet_voice.h"

int main(void) {
    printf("=== TTS 测试 ===\n");
    printf("[1] 轻松语气：\n");
    voice_speak("来了！小美发消息了", "轻松", 1.0f);
    printf("[2] 严肃语气：\n");
    voice_speak("检测到对方有异常特征", "严肃", 0.9f);
    printf("[3] 闭嘴语气（最慢）：\n");
    voice_speak("你先缓缓", "闭嘴", 0.8f);
    printf("=== 测试完成 ===\n");
    return 0;
}
