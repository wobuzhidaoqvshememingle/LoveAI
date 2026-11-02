/* rules/global_optimum.h — 局部最优检测头文件 */
#ifndef LOVEAI_GLOBAL_OPTIMUM_H
#define LOVEAI_GLOBAL_OPTIMUM_H

int is_safe_topic(const char *msg);
void global_optimum_feed(const char *msg);
int global_optimum_stuck(void);
const char *global_optimum_suggest(void);

#endif
