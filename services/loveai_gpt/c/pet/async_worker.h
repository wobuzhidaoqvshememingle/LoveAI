// async_worker.h - 异步后台任务
#ifndef LOVEAI_ASYNC_H
#define LOVEAI_ASYNC_H
#ifdef __cplusplus
extern "C" {
#endif
void async_submit(const char *task_type, const char *msg);
const char *async_poll_result(void);  // 返回结果字符串，无任务返回 NULL
#ifdef __cplusplus
}
#endif
#endif
