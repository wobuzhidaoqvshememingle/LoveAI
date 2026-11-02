// emotion_bank.h - 情绪银行
#ifndef LOVEAI_EMOTION_BANK_H
#define LOVEAI_EMOTION_BANK_H
#ifdef __cplusplus
extern "C" {
#endif
void emotion_bank_deposit(int amt);
void emotion_bank_withdraw(int amt);
int emotion_bank_balance(void);
#ifdef __cplusplus
}
#endif
#endif
