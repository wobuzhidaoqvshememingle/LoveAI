/* rules/pitfalls.c — 避坑闸六条（来自多贝里《清醒思考的艺术》）
 * 每次给建议前过六条
 */
#include <stdio.h>
#include <string.h>

/* 1. 确认偏误反证：下结论前先找一条能推翻自己的反证 */
int pitfalls_check_confirmation_bias(const char *suggestion, const char *counter_arg) {
    printf("[避坑1·确认偏误] 建议=%s\n  反证=%s\n", suggestion, counter_arg);
    return 1; /* 1=过了 */
}

/* 2. 沉没成本清零：划掉"已投入多少"，只问从零开始还会选吗 */
int pitfalls_check_sunk_cost(int already_invested, int still_worth) {
    printf("[避坑2·沉没成本] 已投入=%d 还值得吗=%s\n",
           already_invested, still_worth ? "是" : "否");
    return still_worth;
}

/* 3. 幸存偏误：见成功案例先问失败的去哪了 */
int pitfalls_check_survivorship(int success_count, int fail_count) {
    int total = success_count + fail_count;
    if (total == 0) return 0;
    float rate = (float)success_count / total;
    printf("[避坑3·幸存偏误] 成功率=%.2f (成功%d/失败%d)\n", rate, success_count, fail_count);
    return rate > 0.1f; /* 失败率 >90% 就别推荐了 */
}

/* 4. 权威降级：把"谁说的"和"对不对"分开 */
int pitfalls_check_authority(const char *source, int source_is_expert) {
    printf("[避坑4·权威降级] 来源=%s 是专家吗=%s\n", source, source_is_expert ? "是" : "否");
    return 1;
}

/* 5. 从众暂停："大家都这么做"→按暂停 */
int pitfalls_check_conformity(int everyone_does_it) {
    printf("[避坑5·从众暂停] 大家都这么做=%s，我暂停一下\n", everyone_does_it ? "是" : "否");
    return 1;
}

/* 6. 过度自信悲观起点：做计划先列最坏情况 */
int pitfalls_check_overconfidence(const char *worst_case) {
    printf("[避坑6·过度自信] 最坏情况=%s\n", worst_case);
    return 1;
}

/* 过全部六条，返回 1=全过 */
int pitfalls_run_all(const char *suggestion, const char *counter_arg,
                     int invested, int worth, int succ, int fail,
                     const char *source, int expert, int everyone,
                     const char *worst) {
    int ok = 1;
    ok &= pitfalls_check_confirmation_bias(suggestion, counter_arg);
    ok &= pitfalls_check_sunk_cost(invested, worth);
    ok &= pitfalls_check_survivorship(succ, fail);
    ok &= pitfalls_check_authority(source, expert);
    ok &= pitfalls_check_conformity(everyone);
    ok &= pitfalls_check_overconfidence(worst);
    printf("=== 六条全过? %s ===\n", ok ? "是" : "否，打回");
    return ok;
}

#ifdef PITFALLS_TEST
int main(void) {
    pitfalls_run_all(
        "每天主动联系她",
        "她可能觉得烦",
        5, 1,  /* 已投入5次，还值得 */
        3, 10,  /* 成功3 失败10 */
        "抖音爆款", 0,  /* 来源不是专家 */
        1,  /* 大家都这么做 */
        "她把我拉黑"
    );
    return 0;
}
#endif
