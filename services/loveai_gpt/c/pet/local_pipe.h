/* local_pipe.h - C 侧 named pipe 本地回环 */
#ifndef LOCAL_PIPE_H
#define LOCAL_PIPE_H

int local_pipe_init(const char *name);
int local_pipe_write(const unsigned char *data, int len);
void local_pipe_shutdown(void);

#endif
