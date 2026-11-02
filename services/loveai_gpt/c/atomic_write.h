// atomic_write.h - 原子写配置文件
#ifndef LOVEAI_ATOMIC_WRITE_H
#define LOVEAI_ATOMIC_WRITE_H
#ifdef __cplusplus
extern "C" {
#endif
int atomic_write_json(const char *path, const char *content);
#ifdef __cplusplus
}
#endif
#endif
