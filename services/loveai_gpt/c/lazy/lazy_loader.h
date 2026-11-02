// lazy_loader.h - 懒加载 / mmap 分模块加载
#ifndef LOVEAI_LAZY_H
#define LOVEAI_LAZY_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    const char *name;       // 模块名
    const char *path;       // .mmap 文件路径
    int size;               // 文件大小（字节）
    int loaded;              // 是否已加载
    void *map;               // mmap 句柄
} LazyModule;

// 初始化注册表（注册 counter/ex/emotion/gottman/oxytocin 等模块）
void lazy_init(void);

// 按需加载模块（mmap），返回映射指针
void *lazy_load(const char *name);

// 卸载模块（munmap）
void lazy_unload(const char *name);

// 打印状态：常驻 KB + 待加载模块数
void lazy_status(char *buf, int bufsz);

// 常驻内存估算（基础层：BPE词表 + FSM + 最小对话头）
int lazy_resident_kb(void);

#ifdef __cplusplus
}
#endif

#endif
