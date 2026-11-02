// pet_locksmith.c - File Locksmith 进程端口检查
#include <windows.h>
#include <tlhelp32.h>
#include <stdio.h>

void pet_locksmith_scan(void) {
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    PROCESSENTRY32 pe = {0};
    pe.dwSize = sizeof(pe);
    int count = 0;
    if (Process32First(snap, &pe)) {
        do { count++; } while (Process32Next(snap, &pe));
    }
    CloseHandle(snap);
    fprintf(stderr, "[locksmith] running processes: %d\n", count);
}
