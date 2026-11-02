// pet_wechat_bridge.h - 桌宠订阅微信新消息事件
#ifndef LOVEAI_PET_WECHAT_H
#define LOVEAI_PET_WECHAT_H

#include "pet_persona.h"

#ifdef __cplusplus
extern "C" {
#endif

// 收到 wechat_new_message 事件：更新 persona + 返回气泡文案
// sender: 发送人名；preview: 消息预览前20字
// bubble_buf/bufsz: 输出气泡文案
void pet_on_wechat_msg(PetPersona *p, const char *sender, const char *preview,
                      char *bubble_buf, int bufsz);

#ifdef __cplusplus
}
#endif

#endif
