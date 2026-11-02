# LoveAI-GPT 收尾报告（5000 步重训 + C CLI 编译）

## 1. C 编译器
- **路径**: `C:\Users\87433\mingw64\bin\gcc.exe`
- **版本**: gcc (MinGW-W64 x86_64-ucrt-posix-seh) 16.2.0 (winlibs, r3)
- **下载源**: github.com/brechtsanders/winlibs_mingw release 16.2.0posix-23.1.3-14.0.0-ucrt-r3
- **zip 大小**: 276,414,382 bytes（完整，与 GitHub API 报告 size 一致，无损坏）

## 2. loveai_gpt_cli.exe
- **路径**: `services/loveai_gpt/c/loveai_gpt_cli.exe`
- **大小**: 90,958 bytes (≈89 KB)
- **独立运行**: 不依赖 python.exe，仅需 `LOVEAI_GPT_DIR` 指向模型目录
- **编译命令**: `gcc -O2 -std=c11 -o loveai_gpt_cli.exe generate.c tokenizer.c model.c -lm`

### 修过的 C 代码 bug
1. `model_forward` 调用参数不匹配（generate.c 传 3 参，头文件声明 4 参）→ 补 NULL cache
2. PyTorch Linear 权重是 (out, in) 行主序，原 C 代码按 (in, out) 索引 → 全部转置修复（QKV/out_proj/MLP fc/proj）
3. lm_head 与 wte 权重共享，但单独加载 `lm_head_weight.bin` 更稳
4. GELU 从 ReLU 近似改为 tanh 近似（与 PyTorch 一致）
5. Windows 下 `mkdir()` 需要 `<direct.h>`
6. **关键**: vocab.txt 里有一个 0x1A (Ctrl+Z) 字节，Windows 文本模式 fopen("r") 会把它当 EOF，导致 C tokenizer 只加载了 1676/6000 个词 → 改为 fopen("rb") 二进制模式

## 3. 重训结果
- **配置**: batch=8, max_steps=5000, warmup=200, cosine decay, lr=3e-4, 2 线程 CPU
- **训练耗时**: 4795s (≈80 分钟)
- **参数量**: 2.98M（不变）
- **词表**: 6000（重新训练 BPE，3375 次合并）

### Loss 曲线（前后对比）
| 指标 | 旧 (1200步, batch=2) | 新 (5000步, batch=8) |
|---|---|---|
| 初始 loss | ~8.4 | 8.42 |
| 最终 loss | **5.97** | **1.339** |
| 下降幅度 | — | **84.1%** |

关键节点：step 1800 首次跌破 3.5 (3.50)，step 3000 到 2.10，step 5000 收敛到 1.34。

## 4. Smoke Test（Python, 5 条 prompt）
```
Q: 用户: 你在干嘛 / 蛋卷:
A: [懂我]

Q: 用户: 今天好累 / 蛋卷:
A: [赶上小区了，有九稳回厂里面收到他是去冲针]

Q: 用户: 周末去哪玩 / 蛋卷:
A: []

Q: 用户: 她回消息越来越慢 / 蛋卷:
A: [冷战，她不用说随便一下再想你愿意要来感一点发来来情绪低，别用你必须要搞得慌]

Q: 用户: 我们什么关系 / 蛋卷:
A: [该问归归的事挺好]
```

## 5. C CLI 实测
```
prompt "用户: 你在干嘛\n蛋卷:" →
  "走风天重蛋卷: 先共情情绪再说事：'这确实让你委屈了'天天风成风成可：三就是天天天我爱你风风步能力重-天邱雨能力风"

prompt "用户: 她回消息越来越慢\n蛋卷:" →
  "三风天、就是天天百成风风成天天重右天天天蛋卷: 回避型：焦虑低+回避高，强调独立，遇问题就冷战风百-能力种"
```
C 端能正确加载全部 6000 词表，输出含可识别短语（"先共情情绪再说事"、"回避型：焦虑低+回避高"、"我爱你"）。

## 6. 自检清单
- [x] g++/gcc 出版本号 (16.2.0)
- [x] loveai_gpt_cli.exe 编译产出 (90KB)，独立运行不依赖 python.exe
- [x] 重训 loss 曲线打印：8.42 → 1.34（旧 5.97）
- [x] smoke_test.py 输出 5 条回复
- [x] digital_twin.py 导入无报错
- [x] C CLI 加载新权重输出中文

## 7. 已知局限
1. **过拟合**: 仅 327 个 block_size=256 的训练样本，5000 步后 train loss 1.34 已严重记忆，泛化弱——输出在训练语料里的高频短语（"先共情情绪再说事"、"回避型：焦虑低+回避高"）和乱码碎片之间摇摆。
2. **模型太小**: 2.98M 参数 / 4 层 / d=192，无法生成连贯长句；要达到"像人说话"需要至少 20-50M 参数 + 10x 数据。
3. **C 端是 naive forward**: 每步重算全部位置的 attention（O(T²)），没有 KV cache；block_size=256 时可接受，再长会慢。
4. **C train.c 未编译**: backward 是占位实现，训练完全走 Python 端。
5. **数据量**: 3653 行 JSONL / 18 万字符，对 GPT 来说远不够；需要万倍量级数据才能产出可用对话。
