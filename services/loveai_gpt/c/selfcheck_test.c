// selfcheck_test.c
#include <stdio.h>
#include "selfcheck.h"

int main(void) {
    CapabilityReport r = selfcheck_run();
    char buf[256];
    selfcheck_print(&r, buf, sizeof(buf));
    printf("%s\n", buf);
    return 0;
}
