// ex_recovery.h - 分手挽回 5 阶段状态机
#ifndef LOVEAI_EX_RECOVERY_H
#define LOVEAI_EX_RECOVERY_H

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    EX_ACUTE = 0,       // 急性期：刚分手，情绪失控
    EX_NO_CONTACT,      // 断联期：不联系，自我重建
    EX_CLARIFYING,      // 厘清期：复盘分手原因
    EX_FIRST_PING,      // 首次试探：低压力复联
    EX_REBUILDING,      // 重建信任期
    EX_SOLIDIFYING,     // 巩固期
    EX_STOPPED          // 红旗硬终止
} ExStage;

// 状态机推进：根据已断联天数 + 信号分 自动进入下一阶段
ExStage ex_advance(ExStage cur, int no_contact_days, int signal_score);

// 阶段中文名
const char *ex_stage_name(ExStage s);

// 阶段建议（输出到 buf）
void ex_stage_advice(ExStage s, int no_contact_days, char *buf, int bufsz);

// 断联倒计时：days=已断联天数，输出建议
void no_contact_timer(int days, char *buf, int bufsz);

// 破戒检测（偷看社媒/酒后发消息）→ 返回 1=破戒，需重置
int no_contact_relapse(const char *msg);

// 复联信号打分：返回总分，建议写入 buf
int signal_score(const char *msg, char *buf, int bufsz);

// 红旗硬终止：命中返回 1
int red_flag_check(const char *msg, char *buf, int bufsz);

// 复合准备度量表（简化版 15 题，给答案数组 0/1，返回总分 0-30）
// answers[i] = 1=是(已做到)，0=否
int readiness_quiz(const int answers[15], char *buf, int bufsz);

#ifdef __cplusplus
}
#endif

#endif
