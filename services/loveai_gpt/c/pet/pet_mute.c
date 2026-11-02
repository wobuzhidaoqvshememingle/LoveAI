// pet_mute.c - Video Conference Mute 多快捷键
#include <windows.h>
#include <stdio.h>
void pet_mute_register_all(void) {
    RegisterHotKey(NULL, 2, MOD_CONTROL|MOD_ALT, 'W');  // Ctrl+Alt+W
    RegisterHotKey(NULL, 3, MOD_CONTROL|MOD_ALT, 'O');  // Ctrl+Alt+O
    fprintf(stderr, "[mute] hotkeys registered: Ctrl+Alt+W/O\n");
}
