// pet_voice.h - 桌宠 TTS 语音输出
#ifndef LOVEAI_PET_VOICE_H
#define LOVEAI_PET_VOICE_H

#ifdef __cplusplus
extern "C" {
#endif

// TTS 读一句话。tone: "严肃"/"轻松"/"闭嘴"
// speed: 0.8(慢)-1.5(快)，默认1.0
void voice_speak(const char *text, const char *tone, float speed);

// 播放控制
void voice_stop(void);
void voice_pause(void);

// 根据 persona mood 选语气
const char *voice_mood_tone(int mood);

#ifdef __cplusplus
}
#endif

#endif
