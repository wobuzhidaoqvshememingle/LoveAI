/* dxgi_capture.h - DXGI Desktop Duplication 截屏 */
#ifndef DXGI_CAPTURE_H
#define DXGI_CAPTURE_H

int dxgi_capture_init(void);
int dxgi_capture_frame(unsigned char *buf, int buf_size);
void dxgi_capture_shutdown(void);

#endif
