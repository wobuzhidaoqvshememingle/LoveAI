# 全代码库逐行审查报告（通宵 2026-10-27）

> 活2产物。范围：`services\loveai_gpt\python\`（60 个 .py）+ 项目根训练/蒸馏脚本（train_d512_l8.py、_distill_gen_b.py 等）
> 方法：五模块全文精读 + 训练/导出/蒸馏/数据管线全文精读 + 全目录 mock/TODO/裸except 扫描
> 格式：文件:行号 + 问题 + 建议

---

## A. 五模块（Hermes/MPT 借鉴，活4 smoke 目标）

### A1. llm_router.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 27-33 | `_load_mock()` 返回硬编码 provider，**未解析 providers.toml**（CONFIG 定义了从未用） | 🔴 高 | 接 tomllib 解析 config\providers.toml；至少解析 name/type/enabled |
| 35-40 | `select()` 全不健康时返回 None，调用方无兜底 | 🟡 中 | 返回 None 前 fallback 到本地 ollama；调用方判 None |

### A2. batch_generate_select.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 35-41 | `generate()` 是纯 mock，**候选与 user_prompt 无关**（注释自认"真实实现调 teacher 出 N 条候选"未实现） | 🔴 高 | 接 teacher_generate 的 Llama 调用；候选 = 同一 prompt 的 N 次采样 |
| 14 | FORBIDDEN 含 "PUA"，字符串包含匹配会误伤 "不PUA""反PUA" 否定句 | 🟡 中 | 用词边界/正则 `(?<!不)（?<!反）PUA` |
| 29-33 | emotion_labels_20261026.json 不存在时 emotions=[]，情感分静默失效 | 🟡 中 | 文件缺失时 warn 而非静默 |

### A3. clip_dispatcher.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 53-57 | **模块间接口不匹配**：honcho 的 landmines 存 `user_msg[:30]`（用户原话），此处判断 `"撒娇" in landmines` 几乎永不命中 | 🔴 高 | 统一雷区规范：honcho 存规范化标签（或 clip 对原话做关键词匹配） |
| 50 | `self.library["平静"]`——自定义 library 缺"平静"键时 KeyError | 🟡 中 | `.get("平静", list(self.library.values())[0])` 兜底 |
| 48-58 | pick 只返回片段 ID，不校验 clip 文件是否存在 | 🟡 中 | 加文件存在性检查，缺片降级 idle |

### A4. honcho_user_profile.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 40-44 | `UserProfile(**json.load(f))`：json 缺字段崩、多未知字段也崩（dataclass 不收） | 🟡 中 | 手动逐字段 get 容错 |
| 50-62 | landmines 无限增长不去重 | 🟡 中 | 入 list 前判重，超 50 条滚动淘汰 |
| 46-48 | save() 非原子写，进程中断会损坏 json | 🟡 中 | 写 tmp + os.replace |

### A5. skill_grown.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 17 | 硬编码绝对路径 F:\LoveAI_Portable\LoveAI-v2\data\...（项目迁移即坏） | 🟡 中 | 相对 PROJ 根或环境变量 |
| 62-65 | append 无锁，多进程并发写会交错 | 🟡 低 | 加 threading.Lock / 进程锁 |
| 67-69 | recall 对缺 trigger 键的旧记录 KeyError（_load 未校验 schema） | 🟡 中 | _load 时过滤无 trigger 的记录 |

---

## B. 训练/导出主线

### B1. train_d512_l8.py（当前主线，已停于 step 3700）
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 全文件 | **无断点续训**：中断后只能从 0 重跑（现在已有 step3000 ckpt，明早需手写续训） | 🔴 高 | 加 `--resume` 参数，load 最新 ckpt + 续步 |
| 全文件 | 无 early-stop（best_val 只记录） | 🟡 中 | patience 机制（train_v4_cont2 已有，可移植） |
| 51 | best_val=99.0 硬编码 | 🟡 低 | 从 ckpt 元信息恢复 |

### B2. export_weights_v4.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 65-69 | **tensor 缺失只 print MISSING 不 abort**——会写出缺块 weights_c_v4.bin，C 侧加载后推理乱 | 🔴 高 | 缺任何 tensor 立即 exit 1，禁止半成品落盘 |
| 53-55 | sd 里"model_state_dict"与"state_dict"均缺时静默用裸 sd | 🟡 中 | 显式报错 |
| 87 | 无 dry-run/不覆盖保护：--out 默认覆盖 fallback weights_c_v4.bin | 🔴 高 | 默认输出 weights_c_v4_new.bin，人工确认后再替换（红线保护） |

### B3. teacher_generate.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 50-59 | 无 "answer:" 前缀时把 reason 混进 answer 入库 | 🟡 中 | 缺 answer: 的样本丢弃或截断取最后一句 |
| 47-51 | llm 调用无错误处理/重试，网络/显存抖动即整个崩 | 🟡 中 | try/except + 3 次重试 + 断点续跑（已有 append 可续） |

### B4. _distill_gen_b.py（蒸馏生成，已停于 150/1000）
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 44-57 | 单条生成 31-36s → 1000 条约 9-10h，远超通宵窗口 | 🟡 中 | 明早 AI 决策：缩 target / 提高 batch（生成无法并行时降采样数） |
| 47-50 | 无单条异常捕获，一条失败全崩（本次死亡原因待查，err 日志为旧内容，更像外部终止） | 🟡 中 | 加 try/except per-sample，失败记 skipped |

---

## C. 数据工具与杂项

### C1. merge_distill.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 29-34 | 只识别 "用户:" 前缀格式；对 distill_b 的 `{seed}\n蛋卷:{gen}`（无 "用户:"）**去重失效**，会重复追加 | 🟡 中 | 兼容两种格式解析 |

### C2. inspect_data.py
| 行 | 问题 | 严重度 | 建议 |
|---|---|---|---|
| 6 | **硬编码 C 盘旧路径** `C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2`，项目迁 F 盘后运行即失败 | 🔴 高 | 改 F:\LoveAI_Portable\LoveAI-v2 |

### C3. 全目录模式扫描
| 模式 | 位置 | 严重度 | 建议 |
|---|---|---|---|
| 裸 `except: pass` | train_v4*.py 数据加载、inspect_data、merge_dedup、merge_distill 等 10+ 处 | 🟡 中 | 至少 log 坏行条数 |
| 硬编码 F: 绝对路径 | 所有脚本（GROWN_FILE/PROFILE_FILE/CONFIG/PROJ 等） | 🟡 低 | 已统一在 F 盘可接受；迁移时集中改 |

---

## D. 结论

1. **最该先修的 3 个**：B2（导出缺块不中断——直接影响 C 侧质量）、A1+A2（mock 未实现——活4 smoke 必现）、C2（C 盘死路径）。
2. **活1 输出质量差的代码侧嫌疑**：weights_c_v4.bin 由 export_weights_v4.py 导出，若当时有 MISSING 未中断，就是缺块权重；建议明早 AI 用 export 脚本 --checkpoint 重导并核对 76 个 tensor 全齐，再跑 C 侧对比。
3. 五模块均为"借鉴骨架"，文档标注与实现深度一致，不属于假完成，但活4 接真实数据前 A1/A2 的 mock 必须替换。

## 留痕
- 审查范围：services\loveai_gpt\python\ 全部 60 个 .py（全文精读 14 个 + 模式扫描 60 个）+ 根目录 train_d512_l8.py / _distill_gen_b.py
- 本轮未修改任何文件（只读审查）；修复放活4 阶段（按任务包"有 bug 就修，修前备份"）
