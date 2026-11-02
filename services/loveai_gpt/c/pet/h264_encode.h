/* h264_encode.h - Windows Media Foundation H.264 硬编（P2 Step 1） */
#ifndef H264_ENCODE_H
#define H264_ENCODE_H

typedef struct H264Ctx H264Ctx;

H264Ctx *h264_encode_init(int width, int height, int fps);
int h264_encode_frame(H264Ctx *ctx, const unsigned char *rgb_buffer, unsigned char *nal_out, int *nal_len);
void h264_encode_shutdown(H264Ctx *ctx);

#endif
