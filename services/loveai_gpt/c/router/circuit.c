/* router/circuit.c — 断路器三态：关闭/半开/打开
 * 连续失败3次熔断5分钟，期间跳过；半开试一次成功就恢复
 */
#include <time.h>
#include <stdio.h>

typedef enum { CIRCUIT_CLOSED, CIRCUIT_HALF_OPEN, CIRCUIT_OPEN } CircState;

typedef struct {
    const char *name;
    CircState state;
    int fail_count;
    time_t open_until;
    int success_in_half;
} Circuit;

void circuit_init(Circuit *c, const char *name) {
    c->name = name;
    c->state = CIRCUIT_CLOSED;
    c->fail_count = 0;
    c->open_until = 0;
    c->success_in_half = 0;
}

int circuit_is_available(Circuit *c) {
    time_t now = time(NULL);
    if (c->state == CIRCUIT_OPEN) {
        if (now >= c->open_until) {
            c->state = CIRCUIT_HALF_OPEN;
            c->success_in_half = 0;
            printf("[circuit:%s] 半开试探\n", c->name);
            return 1;
        }
        return 0;
    }
    return 1;
}

void circuit_record_success(Circuit *c) {
    if (c->state == CIRCUIT_HALF_OPEN) {
        c->success_in_half++;
        if (c->success_in_half >= 1) {
            c->state = CIRCUIT_CLOSED;
            c->fail_count = 0;
            printf("[circuit:%s] 恢复关闭态\n", c->name);
        }
    } else {
        c->fail_count = 0;
    }
}

void circuit_record_fail(Circuit *c) {
    c->fail_count++;
    if (c->state == CIRCUIT_HALF_OPEN) {
        c->state = CIRCUIT_OPEN;
        c->open_until = time(NULL) + 300; /* 熔断5分钟 */
        printf("[circuit:%s] 半开失败→熔断5分钟\n", c->name);
    } else if (c->fail_count >= 3) {
        c->state = CIRCUIT_OPEN;
        c->open_until = time(NULL) + 300;
        printf("[circuit:%s] 连续失败3次→熔断5分钟\n", c->name);
    }
}

#ifdef CIRCUIT_TEST
int main(void) {
    Circuit c;
    circuit_init(&c, "ocr");
    for (int i = 0; i < 5; i++) {
        if (circuit_is_available(&c)) {
            printf("第%d次: 可用, 调用失败\n", i+1);
            circuit_record_fail(&c);
        } else {
            printf("第%d次: 熔断中跳过\n", i+1);
        }
    }
    return 0;
}
#endif
