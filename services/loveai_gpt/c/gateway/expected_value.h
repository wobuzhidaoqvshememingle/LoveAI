/* gateway/expected_value.h — 贪婪算法打分头文件 */
#ifndef LOVEAI_EXPECTED_VALUE_H
#define LOVEAI_EXPECTED_VALUE_H

typedef struct {
    char text[128];
    float p_win;
    float reward;
    float p_lose;
    float cost;
} Candidate;

void greedy_reset(void);
int greedy_add(const char *t, float pw, float r, float pl, float c);
int greedy_pick(void);
int long_term_pick(float long_bonus);
void greedy_show(void);
const char *greedy_get_text(int idx);

#endif
