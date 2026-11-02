// pet_local_rdp.h - 本地远程桌面窗口（AI 读这个窗口，不直接读微信）
#ifndef PET_LOCAL_RDP_H
#define PET_LOCAL_RDP_H

int pet_local_rdp_init(void);
int pet_local_rdp_track_wechat(void);
int pet_local_rdp_capture(unsigned char *buf, int buf_size);
int pet_local_rdp_click(int x, int y);
int pet_local_rdp_type(const char *text);

#endif
