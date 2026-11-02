// pet_voice.c - 桌宠 TTS（Windows SAPI，零依赖）
#include "pet_voice.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

void voice_speak(const char *text, const char *tone, float speed) {
    if (!text || !*text) return;
    // 语气映射到 SAPI rate（-10慢~10快）
    int rate = 0;
    if (strcmp(tone, "严肃") == 0) rate = -2;
    else if (strcmp(tone, "轻松") == 0) rate = 2;
    else if (strcmp(tone, "闭嘴") == 0) rate = -5;
    // speed 倍率
    int sapi_rate = (int)(rate * speed);
    if (sapi_rate > 10) sapi_rate = 10;
    if (sapi_rate < -10) sapi_rate = -10;

    // shell out 到 PowerShell System.Speech
    char cmd[1024];
    // 转义双引号
    char esc[512]; int j = 0;
    for (const char *p = text; *p && j < 500; p++) {
        if (*p == '"') { esc[j++] = '"'; esc[j++] = '"'; }
        else esc[j++] = *p;
    }
    esc[j] = 0;
    snprintf(cmd, sizeof(cmd),
        "powershell -Command \"Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = %d; $s.Speak('%s');\"",
        sapi_rate, esc);
    printf("[voice] SAPI: %s (tone=%s speed=%.1f)\n", text, tone, speed);
    int ret = system(cmd);
    if (ret != 0) printf("[voice] SAPI 调用失败（返回 %d）\n", ret);
}

void voice_stop(void) {
    printf("[voice] stop\n");
}

void voice_pause(void) {
    printf("[voice] pause\n");
}

const char *voice_mood_tone(int mood) {
    if (mood > 50) return "轻松";
    if (mood < -50) return "严肃";
    return "中性";
}
