/* rules/detour.h — 迂回策略头文件 */
#ifndef LOVEAI_DETOUR_H
#define LOVEAI_DETOUR_H

typedef enum { STAGE_STRANGER, STAGE_FLIRT, STAGE_CLOSE, STAGE_COMFORT } Stage;

void detour_set_stage(Stage s);
const char *detour_rewrite(const char *direct);
int detour_level(void);

#endif
