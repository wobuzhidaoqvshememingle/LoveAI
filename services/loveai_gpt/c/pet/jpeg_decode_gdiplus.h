// jpeg_decode_gdiplus.h - C 侧 GDI+ JPEG 解码接口
#ifndef JPEG_DECODE_GDIPLUS_H
#define JPEG_DECODE_GDIPLUS_H

#ifdef __cplusplus
extern "C" {
#endif

// GDI+ 初始化（主程序启动时调一次）
int jpeg_gdiplus_init(void);

// GDI+ 关闭
void jpeg_gdiplus_shutdown(void);

// 从内存 JPEG 字节解码到 RGB buffer
// jpeg_data: JPEG 字节流
// jpeg_len: JPEG 字节数
// rgb_out: 输出 RGB buffer（调用者分配，宽*高*3）
// out_w/out_h: 输出宽高
// 返回: RGB 字节数，-1 失败
int jpeg_decode_mem(const unsigned char *jpeg_data, int jpeg_len,
                    unsigned char *rgb_out, int rgb_buf_size,
                    int *out_w, int *out_h);

#ifdef __cplusplus
}
#endif

#endif
