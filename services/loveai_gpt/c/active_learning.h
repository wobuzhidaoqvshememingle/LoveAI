// active_learning.h - 主动学习：什么时候该问用户
#ifndef LOVEAI_ACTIVE_LEARNING_H
#define LOVEAI_ACTIVE_LEARNING_H
#ifdef __cplusplus
extern "C" {
#endif
int reply_pipeline_should_ask(const char *feedback_history);
#ifdef __cplusplus
}
#endif
#endif
