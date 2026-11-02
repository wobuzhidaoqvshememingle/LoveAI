// pet_awake.c - 防休眠
#include <windows.h>
#include <stdio.h>

void pet_awake_enable(int on) {
    if (on) SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED);
    else SetThreadExecutionState(ES_CONTINUOUS);
    fprintf(stderr, "[awake] enable=%d\n", on);
}
