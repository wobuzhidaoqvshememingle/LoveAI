// pet_hotkey.c - 快捷键注册
#include <windows.h>
#include <stdio.h>

int pet_hotkey_register(int id, int modifiers, int vk) {
    if (RegisterHotKey(NULL, id, modifiers, vk)) {
        fprintf(stderr, "[hotkey] registered id=%d mod=%d vk=%d\n", id, modifiers, vk);
        return 1;
    }
    fprintf(stderr, "[hotkey] fail id=%d\n", id);
    return 0;
}

int pet_hotkey_poll(void) {
    MSG msg;
    while (PeekMessage(&msg, NULL, 0, 0, PM_REMOVE)) {
        if (msg.message == WM_HOTKEY) return (int)msg.wParam;
    }
    return 0;
}
