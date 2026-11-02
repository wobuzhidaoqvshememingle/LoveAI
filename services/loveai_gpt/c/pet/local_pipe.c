/* local_pipe.c - C 侧 named pipe 本地回环（纯 Win32 API） */
#include <windows.h>
#include <stdio.h>

static HANDLE g_pipe = INVALID_HANDLE_VALUE;

int local_pipe_init(const char *name) {
    char path[256];
    snprintf(path, sizeof(path), "\\\\.\\pipe\\%s", name);
    g_pipe = CreateNamedPipeA(path, PIPE_ACCESS_OUTBOUND, PIPE_TYPE_BYTE | PIPE_WAIT,
                              1, 64*1024, 64*1024, 0, NULL);
    if (g_pipe == INVALID_HANDLE_VALUE) {
        printf("[pipe] CreateNamedPipe fail %d\n", GetLastError());
        return -1;
    }
    printf("[pipe] created %s, waiting for client...\n", path);
    // 等待客户端连接（阻塞）
    BOOL ok = ConnectNamedPipe(g_pipe, NULL);
    if (!ok) {
        DWORD err = GetLastError();
        if (err != ERROR_PIPE_CONNECTED) {
            printf("[pipe] ConnectNamedPipe fail %d\n", err);
            CloseHandle(g_pipe);
            g_pipe = INVALID_HANDLE_VALUE;
            return -1;
        }
    }
    printf("[pipe] client connected\n");
    return 0;
}

int local_pipe_write(const unsigned char *data, int len) {
    if (g_pipe == INVALID_HANDLE_VALUE) return -1;
    DWORD written = 0;
    BOOL ok = WriteFile(g_pipe, data, len, &written, NULL);
    if (!ok) { printf("[pipe] WriteFile fail %d\n", GetLastError()); return -1; }
    return (int)written;
}

void local_pipe_shutdown(void) {
    if (g_pipe != INVALID_HANDLE_VALUE) {
        CloseHandle(g_pipe);
        g_pipe = INVALID_HANDLE_VALUE;
        printf("[pipe] closed\n");
    }
}
