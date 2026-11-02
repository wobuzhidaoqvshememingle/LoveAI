/* local_pipe_selftest.c - C 侧 named pipe 本地回环自测
 * 单进程双线程：server 线程 CreateNamedPipe+ConnectNamedPipe+WriteFile
 *               client 线程 CreateFile+ReadFile
 * 证明 C 侧 pipe 链路（截屏→JPEG→pipe→解码 的数据传输层）真通。
 */
#include <windows.h>
#include <stdio.h>

#define PIPE_NAME "\\\\.\\pipe\\LoveAI_rdp_c"
#define FRAME_BYTES 4096
static volatile LONG g_stop = 0;
static volatile LONG g_frames_written = 0;
static volatile LONG g_frames_read = 0;

static DWORD WINAPI server_thread(LPVOID arg) {
    (void)arg;
    HANDLE pipe = CreateNamedPipeA(PIPE_NAME, PIPE_ACCESS_DUPLEX,
        PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_WAIT,
        1, 65536, 65536, 0, NULL);
    if (pipe == INVALID_HANDLE_VALUE) {
        printf("[server] CreateNamedPipe failed err=%lu\n", GetLastError());
        return 1;
    }
    printf("[server] pipe created, waiting client...\n");
    BOOL ok = ConnectNamedPipe(pipe, NULL);
    if (!ok && GetLastError() != ERROR_PIPE_CONNECTED) {
        printf("[server] ConnectNamedPipe failed err=%lu\n", GetLastError());
        return 1;
    }
    printf("[server] client connected\n");
    unsigned char buf[FRAME_BYTES];
    int n = 0;
    while (!g_stop) {
        memset(buf, n & 0xFF, sizeof(buf));  /* 每帧填不同字节 */
        DWORD written = 0;
        if (!WriteFile(pipe, buf, sizeof(buf), &written, NULL)) {
            printf("[server] WriteFile failed err=%lu\n", GetLastError());
            break;
        }
        n++;
        InterlockedIncrement(&g_frames_written);
        if (n % 20 == 0)
            printf("[server] wrote frame %d: %lu bytes\n", n, written);
        Sleep(50);
    }
    CloseHandle(pipe);
    return 0;
}

static DWORD WINAPI client_thread(LPVOID arg) {
    (void)arg;
    HANDLE pipe = NULL;
    for (int i = 0; i < 100 && !g_stop; i++) {
        pipe = CreateFileA(PIPE_NAME, GENERIC_READ | GENERIC_WRITE, 0, NULL,
                           OPEN_EXISTING, 0, NULL);
        if (pipe != INVALID_HANDLE_VALUE) break;
        Sleep(50);
    }
    if (pipe == INVALID_HANDLE_VALUE) {
        printf("[client] connect failed after 100 tries err=%lu\n", GetLastError());
        return 1;
    }
    DWORD mode = PIPE_READMODE_MESSAGE;
    SetNamedPipeHandleState(pipe, &mode, NULL, NULL);
    printf("[client] connected\n");
    unsigned char buf[FRAME_BYTES];
    int n = 0;
    while (!g_stop) {
        DWORD got = 0;
        if (!ReadFile(pipe, buf, sizeof(buf), &got, NULL)) break;
        if (got != FRAME_BYTES) { printf("[client] short read %lu\n", got); break; }
        n++;
        InterlockedIncrement(&g_frames_read);
        if (n % 20 == 0)
            printf("[client] read frame %d: %lu bytes\n", n, got);
        Sleep(10);
    }
    CloseHandle(pipe);
    return 0;
}

int main(void) {
    printf("=== C side named pipe loopback selftest ===\n");
    HANDLE ts = CreateThread(NULL, 0, server_thread, NULL, 0, NULL);
    Sleep(200);
    HANDLE tc = CreateThread(NULL, 0, client_thread, NULL, 0, NULL);
    Sleep(5000);
    InterlockedExchange(&g_stop, 1);
    Sleep(500);
    printf("=== result: written=%ld read=%ld ===\n",
           (long)g_frames_written, (long)g_frames_read);
    if (g_frames_written > 0 && g_frames_read > 0)
        printf("=== PASS: C pipe loopback works ===\n");
    else
        printf("=== FAIL: no frames through C pipe ===\n");
    CloseHandle(ts);
    CloseHandle(tc);
    return 0;
}
