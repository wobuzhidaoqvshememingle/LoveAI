// pet_pc_test.c - 测试 4 个新模块
#include <stdio.h>
#include <windows.h>
#ifndef MOD_CONTROL
#define MOD_CONTROL 0x0002
#endif
#ifndef MOD_ALT
#define MOD_ALT 0x0001
#endif
void pet_window_always_on_top(int);
void pet_window_layout(const char*);
int pet_launcher_run(const char*);
int pet_hotkey_register(int,int,int);
int pet_hotkey_poll(void);
void pet_awake_enable(int);
int main(void) {
    printf("=== Pet PC Control Test ===\n");
    pet_window_always_on_top(1);
    pet_window_layout("bottom_right");
    pet_awake_enable(1);
    pet_hotkey_register(1, MOD_CONTROL|MOD_ALT, 'L');
    // pet_launcher_run("notepad.exe");  // 会真开记事本，测试注释掉
    printf("done\n");
    return 0;
}
