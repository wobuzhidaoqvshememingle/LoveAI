# 三层降级链落地报告（v3）

## 编译产物
- **loveai_gpt_cli_v3.exe** (119,459 bytes ≈ 117 KB)
- 编译器: gcc 16.2.0 (MinGW-w64 UCRT)

## 降级链流程图
```
用户输入
  │
  ├─ L1: 本地小模型 (rules+skills+memory 流水线)
  │   ├─ 生成回复
  │   ├─ confidence_eval() 打分
  │   │   模板命中 +0.3 / 长度>10字 +0.1 / <unk> -0.2 / 重复>30% -0.2
  │   ├─ score ≥ 0.6 → 输出 [L1]
  │   └─ score < 0.6 → 降级
  │
  ├─ L2: 本地 GGUF (ollama http://localhost:11434)
  │   ├─ gguf_available() 探测
  │   ├─ 在线 → curl POST /api/generate (默认 qwen2.5:3b)
  │   ├─ score ≥ 0.5 → 输出 "本地大模型辅助：..." + memory_record
  │   ├─ 不在线 → stderr "L2 unavailable, fallback L1"
  │   └─ 失败 → 继续降级
  │
  ├─ L3: 云端 DeepSeek 网页版
  │   ├─ cloud_allowed() 频率检查（≤1/min, ≤30/day, 429冷却）
  │   ├─ spawn python/cloud_gateway.py --prompt "..."
  │   ├─ 输出 "💡 云端辅助（DeepSeek 网页版）：..."
  │   └─ 写 data/training/cloud_rounds.jsonl（用户审核后合入训练集）
  │
  └─ 全失败 → "我现在有点乱，你能再说一遍吗？"
```

## 置信度阈值
| 层 | 阈值 | 说明 |
|---|---|---|
| L1→L2 | score < 0.6 | 模板命中+长度分基线 |
| L2→L3 | score < 0.5 | L2 结果再评估 |

## 新增文件
```
c/gateway/
├── confidence.h/c     (置信度评估器)
├── local_gguf.h/c     (L2 ollama HTTP, curl.exe 调)
├── cloud_web.h/c      (L3 spawn python, 频率限制)
└── chain.h/c           (降级链主控 + 经验回流)
python/
└── cloud_gateway.py   (DeepSeek 网页版骨架, 需填 DEEPSEEK_AUTH)
generate_v3.c           (v3 入口, L1 回调 + chain_generate)
```

## cloud_gateway.py 使用说明
1. 登录 https://chat.deepseek.com
2. F12 → Network → 发一条消息 → 找 `/api/v0/chat/completion` 请求
3. 复制 Request Headers 里的 `Authorization: Bearer xxx`
4. 设置环境变量:
   ```
   set DEEPSEEK_AUTH=sk-xxxxxxxxxxxxxxxx
   ```
5. C 端自动调 `python cloud_gateway.py --prompt "..."`

## 测试结果
| 输入 | L1 score | 走的层 |
|---|---|---|
| 用户: 在吗 | 0.60 | L1（刚好过阈值） |
| 用户: 啊 | 0.60 | L1（短输入仍过阈值，未触发 L2） |

> L2/L3 在当前机器上未安装 ollama / 未填 DeepSeek cookie，会自动打印 "L2 unavailable" 并回退 L1，不影响主流程。

## 边界遵守
- 未修改 train.c / model.c / tokenizer.c / rules/ / generate_v2.c
- 新建 model_fwd.c (forward-only) 绕过 model.c WIP backward
- L2/L3 不可用时静默回退 L1，不崩溃
