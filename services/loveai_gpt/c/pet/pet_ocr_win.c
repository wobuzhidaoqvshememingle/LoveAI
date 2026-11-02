// pet/pet_ocr_win.c - 用 Windows 自带 OCR
#include <windows.h>
#include <stdio.h>

char *pet_ocr_win(const char *bmp) {
    static char out[4096];
    char cmd[512];
    snprintf(cmd, sizeof(cmd), "powershell -ExecutionPolicy Bypass -File tools\\windows_ocr.ps1 -bmp %s", bmp);
    FILE *pipe = _popen(cmd, "r");
    if (!pipe) { strcpy(out, "(popen fail)"); return out; }
    out[0] = 0;
    while (fgets(out + strlen(out), sizeof(out) - strlen(out), pipe));
    _pclose(pipe);
    int n = strlen(out);
    while (n>0 && (out[n-1]=='\n'||out[n-1]=='\r')) out[--n]=0;
    return out;
}
