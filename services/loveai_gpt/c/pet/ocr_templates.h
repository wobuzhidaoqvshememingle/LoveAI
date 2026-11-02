// ocr_templates.h - 32x32 字符模板（简化版，只有骨架）
// 格式：每行 32 字符，'#'=黑，'.'=白
// 这里只放 0-9 和几个字的示意，实际要很多像素点
#ifndef OCR_TEMPLATES_H
#define OCR_TEMPLATES_H

typedef struct {
    char ch;
    unsigned char bitmap[32][32];
} OcrTemplate;

// 简化：空模板占位，后续填充
static OcrTemplate templates[] = {
    {'0'}, {'1'}, {'2'}, {'3'}, {'4'}, {'5'}, {'6'}, {'7'}, {'8'}, {'9'},
    {'你'}, {'我'}, {'他'}, {'是'}, {'在'}, {'不'}, {'好'}, {'烦'}, {'累'}, {'了'}
};
#define N_TEMPLATES (sizeof(templates)/sizeof(templates[0]))

#endif
