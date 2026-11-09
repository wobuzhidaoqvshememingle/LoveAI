# 外部借鉴清单 - SolidCraft 浏览器CAD MCP 项目

> 来源：抖音 @未来注释员 视频 + GitHub https://github.com/bherbruck/solidcraft
> 日期：2026-11-07
> Star：14.6k（博主说 1.4万，属实）

---

## 项目一句话

纯 Rust 参数化 3D CAD 应用，桌面/浏览器/CLI/MCP 四端共享同一代码库，改一个参数整个模型自动增量重建，AI 代理通过 MCP 协议直接驱动建模。

---

## 核心机制（三要素拆解）

### 1. 命令目录 + 可序列化命令序列
- **机制**：所有操作（草图/拉伸/倒角/打孔/改参数）都注册成命令，每个命令有 id、参数 JSON Schema、输出 JSON Schema
- **入口**：`list_commands` 列出所有命令，`describe_command` 看参数详情，`execute` 跑单个命令
- **脚本化**：命令序列可以序列化成 JSON 文件，用 CLI 跑、可以回放、可以调试
- **价值**：UI 和 CLI 跑的是同一套命令，UI 只是命令的可视化面板

### 2. Batch 回滚 + 检查点机制
- **机制**：批量执行命令序列前，先存一个检查点（设计状态+撤销历史）
- **失败处理**：序列中任何一步失败，自动回滚到检查点，已执行的步骤全部撤销
- **参数合并（coalesce）**：连续的参数修改合并成一次重建，不用每个参数都触发一次全模型重算
- **价值**：AI 批量操作时不怕中途出错，出错了自动回滚，设计不会变脏

### 3. MCP 服务器 + AI 代理驱动
- **机制**：CAD 应用暴露 MCP 接口，AI 代理通过 JSON-RPC 直接调用 `execute`/`batch`/`measure`/`screenshot` 等工具
- **两种模式**：headless（独立设计会话）/ `--connect`（桥接到正在运行的 app，边跑边看）
- **价值**：AI 不需要人工点 UI，直接用自然语言描述需求，翻译成命令序列，批量执行

---

## LoveAI 映射判断

### ① 【直接拿去用】MCP 服务器

**做什么**：把 LoveAI 核心能力包装成 MCP 工具，让外部 AI（Claude/Cursor/豆包）直接调用

**具体工具**：
| MCP 工具 | 功能 | 对应 LoveAI 模块 |
|---|---|---|
| `analyze_conversation` | 分析一段对话，输出情感指标/侧写/好感度 | analysis_orchestrator |
| `predict_reply` | 预测对方下一句回复的可能方向 | reply_predictor |
| `get_profile` | 查询某个人的六层侧写/情感历史 | profile_engine |
| `generate_suggestion` | 生成回复建议 | reply_generator |
| `get_stats` | 查询当前关系阶段/亲密检测命中 | safety_filter / stats |

**为什么直接拿去用**：
- LoveAI 已经有 llm_gateway 消费 AI，现在反过来——LoveAI 暴露成 MCP 服务，让 AI 消费 LoveAI
- 这是"桥接桌面AI免费积分"的延伸：不只是白嫖 AI 的算力，还要白嫖 AI 的入口
- 外部 AI 可以直接调用 LoveAI 的分析能力，不用用户手动打开 LoveAI UI

**落地优先级**：P2（等核心预测器跑稳后再加）

---

### ② 【借鉴框架】命令目录 + Batch 回滚 + 参数合并

**做什么**：把 LoveAI 的分析编排器改造成"命令序列"式架构

**借鉴点**：
1. **命令目录**：分析编排器的每一步（对话清洗→情感分析→侧写更新→好感度计算→预测）都注册成命令，有 id、参数 schema、输出 schema
2. **可序列化**：整个分析流水线是一个命令序列，可以序列化成 JSON，回放、调试、A/B 测试
3. **Batch 回滚**：如果流水线中间某步失败（LLM 超时/模型报错），自动回滚到上一个稳定状态，不输出脏结果
4. **参数合并**：连续更新多个情感参数（好感度+5、信任度+3、亲密度+2），合并成一次重算，不每个参数都触发一次全链路重跑

**为什么借鉴框架而不是直接用**：
- LoveAI 的编排器已经是模块化的，但没有"命令目录"和"可序列化"的概念
- 思想可以借鉴，但具体实现要按 LoveAI 的 Python 架构来，不是照搬 Rust

**落地优先级**：P1（算法层死磕正确性的一部分）

---

### ③ 【只借原理】参数化特征时间线 + 增量重建

**机制**：改一个参数（比如高度 24→32mm），系统自动沿着特征时间线从后往前重算所有依赖这个参数的特征，不用从头重建整个模型

**对 LoveAI 的启发**：
- LoveAI 的情感预测也是"参数化"的——用户的每一条消息都是一个"特征"
- 如果某个参数改了（比如好感度阈值从 60 调到 70），后面的预测都应该自动重算受影响的部分，而不是全链路重跑

**为什么只借原理**：
- LoveAI 的分析编排器已经是流水线式的，天然就是"增量重建"的思想
- 不需要专门借鉴，已经在做了

---

## 三分类总结

| 类别 | 内容 | 优先级 |
|---|---|---|
| ① 直接拿去用 | LoveAI 暴露成 MCP 服务器，外部 AI 直接调用 | P2 |
| ② 借鉴框架 | 命令目录 + Batch 回滚 + 参数合并，改造分析编排器 | P1 |
| ③ 只借原理 | 参数化时间线增量重建（LoveAI 已在做） | - |

---

## 技术细节备查

- 仓库：https://github.com/bherbruck/solidcraft
- 许可：MIT OR Apache-2.0
- 技术栈：Rust + egui + WASM + truck/solidcore 几何内核
- 四端：Desktop app / Browser app / Headless CLI / MCP server
- 命令数：约 350 个（list_commands 全量约 350KB）
- MCP 工具：list_commands / describe_command / execute / batch / measure / screenshot / export / save / open / new_design / undo / redo / inspect_design
