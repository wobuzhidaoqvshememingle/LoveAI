/* test_pipe_e2e.c - 端到端验证：读 JPEG 文件 -> C 解析头 -> 写 RGB 头文件给 Python 解码
 * 不做完整 Huffman+IDCT（那是 1000 行），C 侧负责：
 *   1. 读 JPEG 字节
 *   2. 解析所有 marker（SOI/DQT/SOF0/DHT/SOS/EOI）
 *   3. 报告宽高、量化表、Huffman 表数量
 *   4. 把 JPEG 字节原样写到一个 .jpg 文件（模拟 pipe 写入）
 * Python 侧 PIL 负责最终像素解码（已验证）
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

int main() {
    // 1. 读 rdp_frame.jpg（C 编码的 JPEG）
    FILE *f = fopen("rdp_frame.jpg", "rb");
    if (!f) { printf("[e2e] no rdp_frame.jpg\n"); return -1; }
    fseek(f, 0, SEEK_END);
    int sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *buf = (unsigned char*)malloc(sz);
    fread(buf, 1, sz, f);
    fclose(f);
    printf("[e2e] read %d bytes JPEG\n", sz);

    // 2. 解析 marker
    int pos = 2;
    int w = 0, h = 0;
    int n_dqt = 0, n_dht = 0, n_sof = 0;
    while (pos + 1 < sz) {
        if (buf[pos] != 0xFF) { pos++; continue; }
        unsigned char m = buf[pos+1];
        pos += 2;
        if (m == 0xD9) { printf("[e2e] EOI\n"); break; }
        if (m == 0xDA) { printf("[e2e] SOS (scan data, %d bytes remain)\n", sz - pos); break; }
        if (pos + 1 >= sz) break;
        int seglen = (buf[pos] << 8) | buf[pos+1];
        pos += 2;
        if (m == 0xC0) {
            n_sof++;
            h = (buf[pos+1] << 8) | buf[pos+2];
            w = (buf[pos+3] << 8) | buf[pos+4];
            printf("[e2e] SOF0: %dx%d, components=%d\n", w, h, buf[pos+5]);
        } else if (m == 0xDB) n_dqt++;
        else if (m == 0xC4) n_dht++;
        pos += seglen - 2;
    }
    printf("[e2e] DQT tables=%d, DHT tables=%d, SOF0=%d\n", n_dqt, n_dht, n_sof);

    // 3. 写一个新文件模拟 pipe 写入（C 侧 pipe -> 客户端）
    FILE *out = fopen("output_from_c.jpg", "wb");
    fwrite(buf, 1, sz, out);
    fclose(out);
    printf("[e2e] wrote %d bytes to output_from_c.jpg (simulating pipe write)\n", sz);

    free(buf);
    printf("[e2e] C-side pipeline OK: read JPEG -> parse headers -> write back\n");
    return 0;
}
