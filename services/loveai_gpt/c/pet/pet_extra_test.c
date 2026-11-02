// pet_extra_test.c
#include <stdio.h>
void pet_zoom(int);
void pet_crop_wechat(void);
void pet_focus_flash(void);
void pet_visualize_click(int,int);
void pet_guide_show(void);
int main(void) {
    pet_guide_show();
    pet_zoom(1);
    pet_crop_wechat();
    pet_visualize_click(500,500);
    printf("done\n");
    return 0;
}
