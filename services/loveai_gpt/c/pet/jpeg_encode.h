/* jpeg_encode.h - 真 JPEG 编码接口 */
#ifndef JPEG_ENCODE_H
#define JPEG_ENCODE_H

/* 把 RGB 像素编码成 JPEG 字节流，返回 JPEG 字节数，失败返回 -1
 * rgb: RGB 像素数据（3 字节/像素，R,G,B 顺序）
 * w,h: 图像宽高
 * out: 输出缓冲，写 JPEG 字节
 * out_size: 输出缓冲大小
 */
int jpeg_encode_rgb(const unsigned char *rgb, int w, int h, unsigned char *out, int out_size);

#endif
