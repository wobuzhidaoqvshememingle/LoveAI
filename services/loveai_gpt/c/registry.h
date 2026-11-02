// registry.h - 全局工具注册中心
#ifndef REGISTRY_H
#define REGISTRY_H

#define REG_MAX 128

typedef void (*registry_fn)(void);

typedef struct {
    const char *name;
    registry_fn fn;
} RegEntry;

void registry_register(const char *name, registry_fn fn);
registry_fn registry_get(const char *name);
int registry_count(void);
void registry_dump(void);

#endif
