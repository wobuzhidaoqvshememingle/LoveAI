/* stb_image_write - v1.16 - public domain - Sean Barrett 2010-2015
 * Simplified stub for LoveAI JPEG encoding.
 */
#ifndef STB_IMAGE_WRITE_H
#define STB_IMAGE_WRITE_H
typedef void stbi_write_func(void *context, void *data, int size);
extern int stbi_write_jpg_to_func(stbi_write_func *func, void *context, int x, int y, int comp, const void *data, int quality);
#endif
