// longmarch/three_disciplines.c - 三大纪律
#include <stdio.h>
int three_disciplines_check(int has_source, int has_verify, int has_log) {
    int pass = has_source && has_verify && has_log;
    printf("[three_disciplines] pass=%d (source=%d verify=%d log=%d)\n",
           pass, has_source, has_verify, has_log);
    return pass;
}
