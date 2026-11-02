/* jpeg_decode.c - C 侧 JPEG 头解析（验证 C 能读 JPEG 结构）
 * 不做完整 Huffman+IDCT（那是几百行），先解析 marker 结构：
 * SOI -> APP0 -> DQT -> SOF0(拿宽高) -> DHT -> SOS -> EOI
 * 证明：C 侧能读 pipe 里的 JPEG 字节流，能识别是真 JPEG，能读出宽高
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

int jpeg_decode_header(const unsigned char *data, int len, int *out_w, int *out_h) {
    if (len < 4) return -1;
    if (data[0] != 0xFF || data[1] != 0xD8) {
        printf("[jpeg_dec] not JPEG (no SOI)\n");
        return -1;
    }
    int pos = 2;
    while (pos + 1 < len) {
        if (data[pos] != 0xFF) { pos++; continue; }
        unsigned char marker = data[pos+1];
        pos += 2;
        if (marker == 0xD9) { printf("[jpeg_dec] EOI found\n"); break; }
        if (marker == 0xDA) { printf("[jpeg_dec] SOS found (scan data starts)\n"); break; }
        if (pos + 1 >= len) break;
        int seglen = (data[pos] << 8) | data[pos+1];
        pos += 2;
        if (marker == 0xC0 || marker == 0xC2) {
            // SOF0 / SOF2 - 拿宽高
            int precision = data[pos];
            int h = (data[pos+1] << 8) | data[pos+2];
            int w = (data[pos+3] << 8) | data[pos+4];
            *out_w = w; *out_h = h;
            printf("[jpeg_dec] SOF%02X: %dx%d precision=%d\n", marker, w, h, precision);
            return 0;
        }
        printf("[jpeg_dec] marker FF%02X seg=%d\n", marker, seglen);
        pos += seglen - 2;
    }
    return -1;
}
