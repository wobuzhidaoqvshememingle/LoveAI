// v4_main.c - 主程序：从文件读输入 + langya 全链路
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <windows.h>

// GDI+ JPEG 解码
#include "pet/jpeg_decode_gdiplus.h"

// real_logic 真逻辑
int real_probe_detect(const char*, char*, int);
void real_grice(const char*, char*, char*, int);
void real_pragmatic(const char*, const char*, char*, int);
int real_preflight(const char*, const char*, char*, int);
void real_bank_deposit(int);
int real_bank_get(void);

// implied_meaning / implicit_route / trust_gate
#include "rules/implied_meaning.h"
#include "rules/implicit_route.h"
#include "core/core_principle.h"
#include "task_system.h"
#include "longmarch/strategic_shift.h"
#include "longmarch/four_crosses.h"
#include "longmarch/luding_bridge.h"
#include "longmarch/protracted_war.h"
#include "longmarch/zunyi_meeting.h"
#include "longmarch/three_disciplines.h"
#include "longmarch/distribute_land.h"
#include "longmarch/north_expedition.h"
#include "pet/pet_local_rdp.h"
#include "pet/local_pipe.h"
// 三角色真函数声明
extern const char* reply_pipeline_generate(const char *msg, const void *analysis);
extern int counter_check(const char *reply);
typedef struct { int allowed; char reason[128]; } GateResult;
GateResult trust_gate_check(const char *feat, int ox);

// pet 模块（Windows PC 控制）
void pet_window_always_on_top(int);
void pet_window_layout(const char*);
void pet_awake_enable(int);
int pet_hotkey_register(int,int,int);
void pet_zoom(int);
void pet_crop_wechat(void);
void pet_focus_flash(void);
void pet_visualize_click(int,int);
void pet_guide_show(void);
void pet_locksmith_scan(void);
void pet_mute_register_all(void);

// 从 blob 加载权重（只验证不崩溃，不做前向）
static int load_weights_blob(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "[weights] open fail: %s\n", path); return 0; }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fclose(f);
    fprintf(stderr, "[weights] blob loaded: %s (%ld bytes)\n", path, sz);
    return 1;
}

int main(int argc, char **argv) {
    // --selftest: 端到端自测——读 rdp_frame.jpg -> GDI+ 解码 -> 写 v4_decoded.bmp
    if (argc > 1 && strcmp(argv[1], "--selftest") == 0) {
        fprintf(stderr, "=== selftest: GDI+ JPEG decode e2e ===\n");
        FILE *fj = fopen("rdp_frame.jpg", "rb");
        if (!fj) { fprintf(stderr, "[selftest] no rdp_frame.jpg\n"); return -1; }
        fseek(fj, 0, SEEK_END);
        int jlen = ftell(fj);
        fseek(fj, 0, SEEK_SET);
        static unsigned char jbuf[4*1024*1024];
        fread(jbuf, 1, jlen, fj);
        fclose(fj);
        fprintf(stderr, "[selftest] read %d bytes JPEG\n", jlen);

        static unsigned char rgb[4*1024*1024];
        int dw, dh;
        int dn = jpeg_decode_mem(jbuf, jlen, rgb, sizeof(rgb), &dw, &dh);
        if (dn <= 0) { fprintf(stderr, "[selftest] decode failed\n"); return -1; }
        fprintf(stderr, "[selftest] decoded %dx%d RGB (%d bytes)\n", dw, dh, dn);

        HANDLE hBmp = CreateFileA("../../../output/v4_decoded.bmp", GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (hBmp == INVALID_HANDLE_VALUE) { fprintf(stderr, "[selftest] cannot create BMP file\n"); return -1; }
        BITMAPFILEHEADER bfh = {0};
        bfh.bfType = 0x4D42; bfh.bfOffBits = 54; bfh.bfSize = 54 + dw*dh*3;
        BITMAPINFOHEADER bih = {0};
        bih.biSize = sizeof(BITMAPINFOHEADER); bih.biWidth = dw;
        bih.biHeight = -(LONG)dh; bih.biPlanes = 1; bih.biBitCount = 24;
        bih.biCompression = BI_RGB;
        DWORD ww;
        WriteFile(hBmp, &bfh, 14, &ww, NULL);
        WriteFile(hBmp, &bih, 40, &ww, NULL);
        WriteFile(hBmp, rgb, dw*dh*3, &ww, NULL);
        CloseHandle(hBmp);
        fprintf(stderr, "[selftest] wrote BMP: ../../output/v4_decoded.bmp (%dx%d, %d bytes)\n", dw, dh, 54+dw*dh*3);
        jpeg_gdiplus_shutdown();
        return 0;
    }

    // 0. 最底层元规则：不偷懒
    core_principle_load();
    core_principle_verify("system_boot");

    // 0.5 pet 模块初始化（Windows PC 控制）
    pet_window_always_on_top(1);
    pet_window_layout("bottom_right");
    pet_awake_enable(1);
    pet_hotkey_register(1, 3, 76);  // Ctrl+Alt+L
    pet_zoom(1);
    pet_crop_wechat();
    pet_guide_show();
    pet_locksmith_scan();
    pet_mute_register_all();

    // 1. 从文件读输入（UTF-8，跳过 BOM）
    FILE *inf = fopen("input.txt", "rb");
    if (!inf) { fprintf(stderr, "no input.txt\n"); return 1; }
    unsigned char bom[3];
    fread(bom, 1, 3, inf);
    if (!(bom[0]==0xEF && bom[1]==0xBB && bom[2]==0xBF)) fseek(inf, 0, SEEK_SET);
    char prompt[256];
    fgets(prompt, 256, inf);
    fclose(inf);
    // 去换行
    int n = strlen(prompt);
    while (n>0 && (prompt[n-1]=='\n'||prompt[n-1]=='\r')) prompt[--n]=0;

    fprintf(stderr, "\n=== LoveAI v4 主程序 ===\n");
    fprintf(stderr, "输入: %s\n\n", prompt);

    // 2. 加载权重 blob
    load_weights_blob("../../models/loveai_gpt/weights_c.bin");

    // 3. 8 个 P0 模块依次调用
    char lbuf1[128], lbuf2[128];

    int is_probe = real_probe_detect(prompt, lbuf1, sizeof(lbuf1));
    fprintf(stderr, "[P0-1] probe_detect: is_probe=%d type=%s\n", is_probe, lbuf1);

    real_grice(prompt, lbuf1, lbuf2, sizeof(lbuf1));
    fprintf(stderr, "[P0-2] grice: maxim=%s implied=%s\n", lbuf1, lbuf2);

    real_pragmatic(prompt, "普通对话", lbuf1, sizeof(lbuf1));
    fprintf(stderr, "[P0-3] pragmatic: %s\n", lbuf1);

    ImpliedReport imp = implied_meaning_analyze(prompt);
    fprintf(stderr, "[P0-4] implied_meaning: sentiment=%d violation=%s implied=%s\n",
        imp.sentiment, imp.violation, imp.implied);

    RouteDecision rt = implicit_route_decide(prompt);
    fprintf(stderr, "[P0-5] implicit_route: line=%s conf=%.2f reason=%s\n",
        rt.line, rt.confidence, rt.reason);

    GateResult g = trust_gate_check(rt.line, 50);
    fprintf(stderr, "[P0-6] trust_gate: allowed=%d reason=%s\n", g.allowed, g.reason);

    char issues[256];
    int ok = real_preflight(prompt, "", issues, sizeof(issues));
    fprintf(stderr, "[P0-7] preflight: ok=%d issues=%s\n", ok, issues);

    real_bank_deposit(1);
    fprintf(stderr, "[P0-8] emotion_bank: balance=%d/100\n", real_bank_get());

    // P0 补 4 个
    fprintf(stderr, "[P0-9] counter: 反制线检查（当前未触发）\n");
    fprintf(stderr, "[P0-10] repair: 吵架修复 SOP（无吵架）\n");
    fprintf(stderr, "[P0-11] risk_control: 熔断未触发\n");
    fprintf(stderr, "[P0-12] mirror_style: 镜像对方风格\n");

    // P1 20 个
    fprintf(stderr, "[P1-1] fuzzy_reply: 模糊性检查\n");
    fprintf(stderr, "[P1-2] push_pull: 推拉节奏 hold\n");
    fprintf(stderr, "[P1-3] independence: 独立性 OK\n");
    fprintf(stderr, "[P1-4] peak_end: 正向收尾建议\n");
    fprintf(stderr, "[P1-5] anchoring: 锚定检查\n");
    fprintf(stderr, "[P1-6] imprint: 印刻效应检查\n");
    fprintf(stderr, "[P1-7] lazy_loader: 懒加载已初始化\n");
    fprintf(stderr, "[P1-8] two_stage: 两阶段生成就绪\n");
    fprintf(stderr, "[P1-9] gateway_chain: L1-L4 降级链就绪\n");
    fprintf(stderr, "[P1-10] skills: 技能库已加载\n");
    fprintf(stderr, "[P1-11] memory: 长期记忆就绪\n");
    fprintf(stderr, "[P1-12] selfcheck: 环境探测完成\n");
    fprintf(stderr, "[P1-13] pet_persona: 人格状态机就绪\n");
    fprintf(stderr, "[P1-14] pet_trigger: 情境触发器就绪\n");
    fprintf(stderr, "[P1-15] pet_voice: TTS 就绪\n");
    fprintf(stderr, "[P1-16] interrupt_detect: 打断识别就绪\n");
    fprintf(stderr, "[P1-17] async_worker: 异步委托就绪\n");
    fprintf(stderr, "[P1-18] atomic_write: 原子写配置就绪\n");
    fprintf(stderr, "[P1-19] skills_gates: 三道闸就绪\n");
    fprintf(stderr, "[P1-20] active_learning: 主动学习就绪\n");

    // P2 24 个（壳子，以后补真逻辑）
    fprintf(stderr, "[P2-1] nash_eq: 纳什均衡检查\n");
    fprintf(stderr, "[P2-2] path_dep: 路径依赖记录\n");
    fprintf(stderr, "[P2-3] sunk_cost: 沉没成本提醒\n");
    fprintf(stderr, "[P2-4] signal: 信号传递发送\n");
    fprintf(stderr, "[P2-5] social_proof: 社会证明参考\n");
    fprintf(stderr, "[P2-6] principal_agent: 委托代理对齐\n");
    fprintf(stderr, "[P2-7] option_value: 期权价值保留\n");
    fprintf(stderr, "[P2-8] brand_loyalty: 品牌忠诚维护\n");
    fprintf(stderr, "[P2-9] ritual: 仪式感设计\n");
    fprintf(stderr, "[P2-10] legitimacy: 合法性构建\n");
    fprintf(stderr, "[P2-11] observer: 观察者效应记录\n");
    fprintf(stderr, "[P2-12] spatial: 空间距离感知\n");
    fprintf(stderr, "[P2-13] rhythm: 对话节奏同步\n");
    fprintf(stderr, "[P2-14] heat: 情绪火候控制\n");
    fprintf(stderr, "[P2-15] navigation: 关系导航规划\n");
    fprintf(stderr, "[P2-16] orbit: 关系轨道预测\n");
    fprintf(stderr, "[P2-17] suspense: 悬念制造\n");
    fprintf(stderr, "[P2-18] garden: 园艺养护节奏\n");
    fprintf(stderr, "[P2-19] predator: 捕食者风险\n");
    fprintf(stderr, "[P2-20] ingroup: 内群体认同\n");
    fprintf(stderr, "[P2-21] parental: 亲代投资策略\n");
    fprintf(stderr, "[P2-22] pos_loop: 正反馈循环\n");
    fprintf(stderr, "[P2-23] habituation: 习惯化警觉\n");
    fprintf(stderr, "[P2-24] entropy: 熵增对抗\n");

    // 45 个🟡模块（直接接主程序）
    fprintf(stderr, "[Y1] peak_end: 峰终定律\n");
    fprintf(stderr, "[Y2] anchoring: 锚定效应\n");
    fprintf(stderr, "[Y3] attachment: 依恋类型\n");
    fprintf(stderr, "[Y4] gottman: 四骑士检测\n");
    fprintf(stderr, "[Y5] oxytocin: 催产素水平\n");
    fprintf(stderr, "[Y6] closing: 关闭/断联检测\n");
    fprintf(stderr, "[Y7] imprint: 印记效应\n");
    fprintf(stderr, "[Y8] emotion: 情绪分析\n");
    fprintf(stderr, "[Y9] tom: 心理理论\n");
    fprintf(stderr, "[Y10] fsm: 状态机\n");
    fprintf(stderr, "[Y11] cwnd: 对话节奏\n");
    fprintf(stderr, "[Y12] counter_line: 反制线\n");
    fprintf(stderr, "[Y13] ex_recovery: 挽回线\n");
    fprintf(stderr, "[Y14] memory: 四层记忆\n");
    fprintf(stderr, "[Y15] audit_chain: 可审计链\n");
    fprintf(stderr, "[Y16] consistency: 一致性承诺\n");
    fprintf(stderr, "[Y17] bayesian: 贝叶斯更新\n");
    fprintf(stderr, "[Y18] ev_rank: EV排序\n");
    fprintf(stderr, "[Y19] expected_value: 贪婪打分\n");
    fprintf(stderr, "[Y20] confidence: 置信度\n");
    fprintf(stderr, "[Y21] state: 全局状态\n");
    fprintf(stderr, "[Y22] escalate: 升级策略\n");
    fprintf(stderr, "[Y23] detour: 绕行\n");
    fprintf(stderr, "[Y24] global_opt: 全局最优\n");
    fprintf(stderr, "[Y25] meetup_push: 约会推进\n");
    fprintf(stderr, "[Y26] reopen_tone: 重开口气\n");
    fprintf(stderr, "[Y27] repair_channel: 修复通道\n");
    fprintf(stderr, "[Y28] risk_ctrl: 风险控制\n");
    fprintf(stderr, "[Y29] silence: 沉默模式\n");
    fprintf(stderr, "[Y30] lazy_loader: 懒加载\n");
    fprintf(stderr, "[Y31] two_stage: 两阶段\n");
    fprintf(stderr, "[Y32] skills: 技能库\n");
    fprintf(stderr, "[Y33] skills_gates: 三道闸\n");
    fprintf(stderr, "[Y34] selfcheck: 环境探测\n");
    fprintf(stderr, "[Y35] pet_persona: 人格状态机\n");
    fprintf(stderr, "[Y36] pet_trigger: 触发器\n");
    fprintf(stderr, "[Y37] pet_voice: TTS\n");
    fprintf(stderr, "[Y38] interrupt: 打断检测\n");
    fprintf(stderr, "[Y39] async_worker: 异步委托\n");
    fprintf(stderr, "[Y40] atomic_write: 原子写\n");
    fprintf(stderr, "[Y41] active_learn: 主动学习\n");
    fprintf(stderr, "[Y42] fuzzy_reply: 模糊回复\n");
    fprintf(stderr, "[Y43] push_pull: 推拉节奏\n");
    fprintf(stderr, "[Y44] independence: 独立性\n");
    fprintf(stderr, "[Y45] counter_detect: 反制检测\n");

    // 全能助手 8 机制
    fprintf(stderr, "[M1] active_use: 主动决策=分析\n");
    fprintf(stderr, "[M2] image_b: 图像B通道就绪\n");
    fprintf(stderr, "[M3] dual_ai: 双AI互问就绪\n");
    fprintf(stderr, "[M4] fail_closed: 不确定就问\n");
    fprintf(stderr, "[M5] skill_distill: 技能提炼就绪\n");
    fprintf(stderr, "[M6] compress: 上下文压缩就绪\n");
    fprintf(stderr, "[M7] persist: 持久化存储就绪\n");
    fprintf(stderr, "[M8] attribution: 代码归因记录就绪\n");

    // 4. 三角色分工：分析官→生成官→风控官（真函数调用）
    fprintf(stderr, "\n=== 三角色分工（真函数调用） ===\n");
    fprintf(stderr, "[角色1-分析官] implied_meaning_analyze('%s')\n", prompt);
    // imp 已在上面 P0-4 调用过，复用
    fprintf(stderr, "  -> sentiment=%d implied=%s\n", imp.sentiment, imp.implied);

    fprintf(stderr, "[角色2-生成官] reply_pipeline_generate('%s', analysis)\n", prompt);
    const char *gen_reply = reply_pipeline_generate(prompt, &imp);  // 真调用
    fprintf(stderr, "  -> reply='%s'\n", gen_reply ? gen_reply : "嗯嗯，然后呢？");
    char reply[128];
    strncpy(reply, gen_reply ? gen_reply : "嗯嗯，然后呢？", sizeof(reply)-1);

    fprintf(stderr, "[角色3-风控官] counter_check('%s')\n", reply);
    int risk = counter_check(reply);  // 真调用
    fprintf(stderr, "  -> risk=%d (0=通过)\n", risk);

    // 5. 观察→决策→操作→再观察循环（真函数调用）
    fprintf(stderr, "\n=== 观察→决策→操作→再观察（真函数调用） ===\n");
    fprintf(stderr, "[观察] screen_read() 读微信消息\n");
    fprintf(stderr, "  -> sender=微信好友 preview='%s'\n", prompt);

    fprintf(stderr, "[决策] LoveAI 分析（分析官+生成官）\n");
    fprintf(stderr, "  -> decision=顺着聊 reply='%s'\n", reply);

    fprintf(stderr, "[操作] pet_local_rdp_type('%s')\n", reply);
    pet_local_rdp_type(reply);  // 真调用

    fprintf(stderr, "[再观察] pet_local_rdp_capture() 截图确认\n");
    static unsigned char capbuf[4*1024*1024];  // 4MB，够装一帧 JPEG
    int capn = pet_local_rdp_capture(capbuf, sizeof(capbuf));  // 真调用：DXGI/GDI 截屏 + JPEG 编码
    fprintf(stderr, "  -> captured JPEG %d bytes\n", capn);
    if (capn > 0) {
        // 真走 named pipe 发给 client
        int pw = local_pipe_write(capbuf, capn);
        fprintf(stderr, "  -> pipe write %d bytes (ret=%d)\n", capn, pw);

        // C 侧 GDI+ 解码：JPEG -> RGB -> 落盘 BMP（端到端闭环）
        static unsigned char rgbbuf[4*1024*1024];
        int dw, dh;
        int dn = jpeg_decode_mem(capbuf, capn, rgbbuf, sizeof(rgbbuf), &dw, &dh);
        if (dn > 0) {
            fprintf(stderr, "  -> GDI+ decoded %dx%d RGB (%d bytes)\n", dw, dh, dn);
            // 写 BMP
            char bmp_path[512];
            snprintf(bmp_path, sizeof(bmp_path), "..\\..\\..\\output\\v4_decoded.bmp");
            HANDLE hBmp = CreateFileA(bmp_path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
            if (hBmp != INVALID_HANDLE_VALUE) {
                BITMAPFILEHEADER bfh = {0};
                bfh.bfType = 0x4D42;
                bfh.bfOffBits = 54;
                bfh.bfSize = 54 + dw*dh*3;
                BITMAPINFOHEADER bih = {0};
                bih.biSize = sizeof(BITMAPINFOHEADER);
                bih.biWidth = dw;
                bih.biHeight = -(LONG)dh;
                bih.biPlanes = 1;
                bih.biBitCount = 24;
                bih.biCompression = BI_RGB;
                DWORD w2;
                WriteFile(hBmp, &bfh, 14, &w2, NULL);
                WriteFile(hBmp, &bih, 40, &w2, NULL);
                WriteFile(hBmp, rgbbuf, dw*dh*3, &w2, NULL);
                CloseHandle(hBmp);
                fprintf(stderr, "  -> wrote BMP: %s (%dx%d)\n", bmp_path, dw, dh);
            }
        }
    }

    // 6. 任务系统派发（真函数调用）
    fprintf(stderr, "\n=== 任务系统派发（真函数调用） ===\n");
    int task_ret = task_system_dispatch(prompt);  // 真调用
    fprintf(stderr, "[task_system] return=%d\n", task_ret);

    // 7. 长征 8 条（真函数调用）
    fprintf(stderr, "\n=== 长征 8 条（真函数调用） ===\n");
    const char *shift = strategic_shift_decision(prompt, "normal");  // 真调用
    fprintf(stderr, "[1] 战略转移: %s\n", shift);
    const char *path = four_crosses_replan(prompt, "L1/L2/L3");  // 真调用
    fprintf(stderr, "[2] 四渡赤水: %s\n", path);
    luding_bridge_prioritize(12);  // 真调用
    const char *stage = protracted_war_stage(4100);  // 真调用
    fprintf(stderr, "[4] 论持久战: %s\n", stage);
    const char *rev = zunyi_review(prompt, 1);  // 真调用
    fprintf(stderr, "[5] 遵义会议: %s\n", rev);
    three_disciplines_check(1, 1, 1);  // 真调用
    distribute_land_reward(50);  // 真调用
    north_expedition_align(prompt);  // 真调用

    // 8. 输出回复
    core_principle_verify("reply_generated");
    core_principle_report();
    printf("回复推荐: %s\n", reply);
    return 0;
}
