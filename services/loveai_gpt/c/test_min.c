#include <stdio.h>
#include <stdlib.h>
int main() {
    printf("hello\n"); fflush(stdout);
    void *p = calloc(4*1024*1024, 1);
    if(!p){printf("calloc failed\n");return 1;}
    printf("allocated 4MB\n");
    free(p);
    return 0;
}
