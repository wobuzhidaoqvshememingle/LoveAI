/* psychology/loss_aversion.c — 损失厌恶
 * 人对失去的敏感度是得到的2.5倍。
 * 用于：提分手/断联建议时，强调"失去这段关系的代价"比"开始新关系"更打动人
 *       让她意识到"你不理我我就走了"的损失
 */
#include <stdio.h>

#define LOSS_AVERSION_K 2.5f

/* 计算"劝她珍惜"的话术权重：损失感 > 收益感 */
float loss_weight(float gain_value) {
    return gain_value * LOSS_AVERSION_K;
}

/* 该不该用"失去感"话术？
 * 关系越近，损失感越强；越远，越强求越烦 */
int should_use_loss_framework(float closeness) {
    return closeness > 0.4f;
}

/* 给出话术方向 */
const char *loss_script_direction(void) {
    return "强调'如果错过我，你会失去一个XXX'，"
           "不要强调'和我在一起你会得到XXX'";
}

#ifdef LOSS_TEST
int main(void) {
    printf("收益=1 时损失权重=%.2f\n", loss_weight(1.0f));
    printf("亲密度0.6该用损失话术? %d\n", should_use_loss_framework(0.6f));
    printf("亲密度0.2该用损失话术? %d\n", should_use_loss_framework(0.2f));
    printf("%s\n", loss_script_direction());
    return 0;
}
#endif
