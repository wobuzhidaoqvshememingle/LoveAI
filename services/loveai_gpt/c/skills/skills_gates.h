// skills_gates.h - 分布检索三道闸
#ifndef LOVEAI_SKILLS_GATES_H
#define LOVEAI_SKILLS_GATES_H
#ifdef __cplusplus
extern "C" {
#endif
int skills_allowed(const char *skill_name, long now);
void skills_record_hit(const char *skill_name, int hit, long now);
#ifdef __cplusplus
}
#endif
#endif
