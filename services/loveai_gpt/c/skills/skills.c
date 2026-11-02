// skills.c - 技能库注册表实现 + 预置 4 类话术
#include "skills.h"
#include <string.h>
#include <stdio.h>

void skills_init(SkillsRegistry *r) {
    memset(r, 0, sizeof(*r));
}

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

const char *skill_category_name(SkillCategory cat) {
    switch (cat) {
        case SKILL_OPENERS:    return "openers";
        case SKILL_ESCALATION: return "escalation";
        case SKILL_REPAIR:     return "repair";
        case SKILL_APOLOGY:    return "apology";
        default: return "unknown";
    }
}

static void add_entry(SkillsRegistry *r, SkillCategory cat,
                      const char *triggers[], int ntrig,
                      const char *reply, const char *source) {
    if (r->n >= SKILL_MAX_TEMPLATES) return;
    SkillEntry *e = &r->entries[r->n++];
    e->id = r->n;
    strncpy(e->category, skill_category_name(cat), SKILL_CAT_LEN-1);
    e->n_triggers = ntrig < SKILL_MAX_TRIGGERS ? ntrig : SKILL_MAX_TRIGGERS;
    for (int i = 0; i < e->n_triggers; i++) {
        strncpy(e->triggers[i], triggers[i], 31);
    }
    strncpy(e->reply_template, reply, SKILL_TEXT_LEN-1);
    strncpy(e->source, source, 63);
}

void skills_preset(SkillsRegistry *r) {
    // --- openers 开场白 ---
    {
        const char *t1[] = {"在吗", "嗨", "你好", "hi", "HELLO"};
        add_entry(r, SKILL_OPENERS, t1, 5,
                  "在呢，刚在想你今天过得怎么样", "preset");
        const char *t2[] = {"忙吗", "干嘛呢", "在干嘛"};
        add_entry(r, SKILL_OPENERS, t2, 3,
                  "不忙呀，正好在等你找我", "preset");
    }
    // --- escalation 暧昧升温 ---
    {
        const char *t1[] = {"想你", "抱抱", "亲亲"};
        add_entry(r, SKILL_ESCALATION, t1, 3,
                  "我也想你，过来让我抱抱", "preset");
        const char *t2[] = {"喜欢你", "爱你"};
        add_entry(r, SKILL_ESCALATION, t2, 2,
                  "听到你这么说，我心里暖暖的", "preset");
    }
    // --- repair 冲突修复 ---
    {
        const char *t1[] = {"你吃了吗", "吃饭了吗", "在干嘛"};
        add_entry(r, SKILL_REPAIR, t1, 3,
                  "还没呢，你提醒我才觉得饿了。刚才的事，咱们翻篇好不好", "preset");
        const char *t2[] = {"还生气吗", "你还在吗"};
        add_entry(r, SKILL_REPAIR, t2, 2,
                  "不生气了，就是有点委屈，你哄哄我就好", "preset");
    }
    // --- apology 道歉 ---
    {
        const char *t1[] = {"对不起", "抱歉", "我错了"};
        add_entry(r, SKILL_APOLOGY, t1, 3,
                  "我接受你的道歉。其实我也有不对的地方，我们说开就好", "preset");
        const char *t2[] = {"别生气了", "原谅我"};
        add_entry(r, SKILL_APOLOGY, t2, 2,
                  "好，这次我原谅你了，下次不许再这样了啊", "preset");
    }
}

const char *skills_lookup(SkillsRegistry *r, SkillCategory cat, const char *user_input) {
    const char *catname = skill_category_name(cat);
    for (int i = 0; i < r->n; i++) {
        SkillEntry *e = &r->entries[i];
        if (strcmp(e->category, catname) != 0) continue;
        for (int j = 0; j < e->n_triggers; j++) {
            if (contains(user_input, e->triggers[j])) {
                return e->reply_template;
            }
        }
    }
    return NULL;
}

int skills_add(SkillsRegistry *r, SkillCategory cat, const char *trigger,
               const char *reply, const char *source) {
    if (r->n >= SKILL_MAX_TEMPLATES) return -1;
    const char *trig[] = {trigger};
    add_entry(r, cat, trig, 1, reply, source);
    return r->n - 1;
}
