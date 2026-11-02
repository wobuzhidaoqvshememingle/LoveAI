// skills.h - LoveAI 技能库注册表（ECC Skills 机制本地版）
#ifndef LOVEAI_SKILLS_H
#define LOVEAI_SKILLS_H

#ifdef __cplusplus
extern "C" {
#endif

#define SKILL_MAX_TEMPLATES 64
#define SKILL_MAX_TRIGGERS 6
#define SKILL_TEXT_LEN 128
#define SKILL_CAT_LEN 32

typedef enum {
    SKILL_OPENERS = 0,   // 搭讪开场白
    SKILL_ESCALATION,    // 暧昧升温
    SKILL_REPAIR,        // 冲突修复
    SKILL_APOLOGY,       // 道歉话术
    SKILL_CATEGORY_COUNT
} SkillCategory;

typedef struct {
    int  id;
    char category[SKILL_CAT_LEN];
    char triggers[SKILL_MAX_TRIGGERS][32];  // 触发关键词
    int  n_triggers;
    char reply_template[SKILL_TEXT_LEN];
    char source[64];       // 来源：preset / learned
} SkillEntry;

typedef struct {
    SkillEntry entries[SKILL_MAX_TEMPLATES];
    int n;
} SkillsRegistry;

void skills_init(SkillsRegistry *r);
void skills_preset(SkillsRegistry *r);  // 加载预置 4 类话术
// 查找：根据 category + 用户输入关键词命中，返回 reply_template（未命中返回 NULL）
const char *skills_lookup(SkillsRegistry *r, SkillCategory cat, const char *user_input);
// 沉淀新话术（持续学习）
int skills_add(SkillsRegistry *r, SkillCategory cat, const char *trigger,
               const char *reply, const char *source);
const char *skill_category_name(SkillCategory cat);

#ifdef __cplusplus
}
#endif

#endif
