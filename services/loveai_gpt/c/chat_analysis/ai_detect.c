/* chat_analysis/ai_detect.c — 识别对方回复是否像 AI 生成
 *
 * 检测特征：
 *   1. 句式过于规整（句号 / 逗号比例失衡）
 *   2. 缺少口语化停顿词（嗯 / 啊 / 哦 / 哈哈）
 *   3. emoji 使用规律（连续出现或完全没有）
 *   4. 句子长度方差过小（每句都差不多长）
 *   5. 过度使用书面语连接词（因此 / 此外 / 然而 / 综上所述）
 *
 * 输出 0.0~1.0 的 AI 概率分。
 * 带 #ifdef AI_DETECT_MAIN 的 main() 自测入口。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <ctype.h>

/* 中文字符是 UTF-8 多字节（3 字节）。这里按字节统计即可，
 * 因为我们关心的是标点比例、连接词命中、停顿词命中这些粗粒度信号。
 */

/* 统计字符（非 ASCII）个数：粗略按 UTF-8 首字节 >= 0x80 算一个字 */
static int count_cjk_chars(const char *s) {
    int n = 0;
    for (; *s; s++) {
        if ((unsigned char)*s >= 0x80) n++;
    }
    return n;
}

/* 统计某子串出现次数（简单朴素匹配，足够用） */
static int count_substr(const char *text, const char *sub) {
    size_t slen = strlen(sub);
    int n = 0;
    const char *p = text;
    while ((p = strstr(p, sub)) != NULL) {
        n++;
        p += slen;
    }
    return n;
}

/* 统计句子数（按 。！？.!? 分句） */
static int count_sentences(const char *text) {
    int n = 0;
    for (; *text; text++) {
        if (*text == '。' || *text == '！' || *text == '？' ||
            *text == '.' || *text == '!' || *text == '?') n++;
    }
    return n > 0 ? n : 1;
}

/* 句子长度方差（按字符数，0-1 归一化思路：方差越大越像人写） */
static double sentence_len_variance(const char *text) {
    /* 粗略：按句号切分，统计每段字符数 */
    int lens[64];
    int n = 0;
    int cur = 0;
    for (; *text && n < 63; text++) {
        unsigned char c = (unsigned char)*text;
        if (c == '。' || c == '！' || c == '？' ||
            c == '.' || c == '!' || c == '?') {
            lens[n++] = cur;
            cur = 0;
        } else if (c >= 0x80) {
            cur++; /* 一个汉字算 1 */
        } else if (!isspace(c)) {
            cur++;
        }
    }
    if (n < 2) return 0.0; /* 太短，方差信号弱 */

    double mean = 0.0;
    for (int i = 0; i < n; i++) mean += lens[i];
    mean /= n;

    double var = 0.0;
    for (int i = 0; i < n; i++) {
        double d = lens[i] - mean;
        var += d * d;
    }
    var /= n;
    return var; /* 人写的通常 > 20，AI 写的通常 < 10 */
}

double detect_ai_probability(const char *text) {
    if (!text || !*text) return 0.0;

    double score = 0.0; /* 0.0 = 肯定是人写，1.0 = 肯定是 AI */

    /* 特征 1：句号 / 逗号比例。AI 喜欢用句号收尾，逗号少 */
    int periods = count_substr(text, "。") + count_substr(text, ".");
    int commas  = count_substr(text, "，") + count_substr(text, ",");
    int total_punct = periods + commas;
    if (total_punct > 0) {
        double period_ratio = (double)periods / total_punct;
        /* 人写的 ratio 通常 0.3-0.5，AI 常 > 0.6 */
        if (period_ratio > 0.6) score += 0.20;
        else if (period_ratio > 0.5) score += 0.10;
    }

    /* 特征 2：缺少口语停顿词。人聊天必有 嗯 / 啊 / 哦 / 哈哈 */
    int fillers = count_substr(text, "嗯") + count_substr(text, "啊") +
                  count_substr(text, "哦") + count_substr(text, "哈哈") +
                  count_substr(text, "呀") + count_substr(text, "呢");
    int cjk = count_cjk_chars(text);
    if (cjk > 30) {
        double filler_density = (double)fillers / cjk;
        if (filler_density < 0.01) score += 0.20; /* 几乎没有口语词 */
        else if (filler_density < 0.03) score += 0.10;
    }

    /* 特征 3：过度使用书面语连接词 */
    int connectors = count_substr(text, "因此") + count_substr(text, "此外") +
                     count_substr(text, "然而") + count_substr(text, "综上所述") +
                     count_substr(text, "首先") + count_substr(text, "其次") +
                     count_substr(text, "最后") + count_substr(text, "值得注意的是");
    if (connectors >= 3) score += 0.20;
    else if (connectors >= 1) score += 0.10;

    /* 特征 4：句子长度方差过小 */
    double var = sentence_len_variance(text);
    if (var < 8.0 && cjk > 40) score += 0.15;
    else if (var < 15.0 && cjk > 40) score += 0.07;

    /* 特征 5：完全没有 emoji / 颜文字，且文本很长 */
    int has_emoji = count_substr(text, "😊") + count_substr(text, "😂") +
                    count_substr(text, "👍") + count_substr(text, "~") +
                    count_substr(text, "～");
    if (has_emoji == 0 && cjk > 60) score += 0.10;

    /* 封顶 */
    if (score > 1.0) score = 1.0;
    if (score < 0.0) score = 0.0;
    return score;
}

#ifdef AI_DETECT_MAIN
int main(void) {
    const char *samples[4];
    samples[0] = "嗯……我也不太确定欸，哈哈，你说的好像也有道理呀。";
    samples[1] = "因此，我们需要综合考虑各方面因素。此外，值得注意的是，"
                 "然而这并不意味着结论是唯一的。综上所述，首先要明确目标，"
                 "其次要制定计划，最后要严格执行。";
    samples[2] = "好的我知道了。你说的对。我会注意的。谢谢提醒。";
    samples[3] = "哈哈哈哈哈这也太好笑了吧！！！我刚才差点笑出声，"
                 "嗯……不对，等一下，你确定是这样吗？我总觉得哪里怪怪的呀～";

    for (int i = 0; i < 4; i++) {
        double p = detect_ai_probability(samples[i]);
        printf("sample %d: ai_prob=%.3f  text=%s\n", i, p, samples[i]);
    }
    return 0;
}
#endif
