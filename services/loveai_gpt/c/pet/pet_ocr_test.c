// pet_ocr_test.c
#include <stdio.h>
char *pet_ocr_capture(int,int,int,int);
int main(void) {
    printf("=== Pet OCR Test ===\n");
    char *t = pet_ocr_capture(100, 100, 500, 300);
    printf("OCR: %s\n", t);
    return 0;
}
