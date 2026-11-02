// emotion_bank.c
#include "emotion_bank.h"
static int g_bank = 50;
void emotion_bank_deposit(int amt) { g_bank += amt; if (g_bank>100) g_bank=100; }
void emotion_bank_withdraw(int amt) { g_bank -= amt; if (g_bank<0) g_bank=0; }
int emotion_bank_balance(void) { return g_bank; }
