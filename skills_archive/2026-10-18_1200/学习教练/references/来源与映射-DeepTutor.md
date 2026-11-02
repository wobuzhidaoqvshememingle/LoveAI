# 学习教练 · 来源与映射（provenance）

本文件是「学习教练」技能的溯源记录，也按 全能助手·外部机制汲取 E2 的做法做一次 **provenance 留痕**。

## 一、来源

| 项 | 内容 |
|---|---|
| 项目 | HKUDS/DeepTutor（GitHub：https://github.com/HKUDS/DeepTutor） |
| 出品 | 香港大学数据智能实验室（Data Intelligence Lab @ HKU，HKUDS） |
| 许可 | Apache-2.0 |
| 论文 | DeepTutor: Towards Agentic Personalized Tutoring，arXiv:2604.26962v1；作者 Bingxi Zhao, Jiahao Zhang, Xubin Ren, Zirui Guo, Tianzhe Chu, Yi Ma, Chao Huang |
| 包 | PyPI `deeptutor`（最新 v1.6.14，2026-10-08） |
| 官网/文档 | https://deeptutor.info/ |
| 触发来源 | 抖音分享链接 https://v.douyin.com/oQSoQg0aGdU/（标题即写明 #DeepTutor） |
| 核实时间 | 2026-10-18（依据：GitHub 仓库页 / PyPI 页面 / arXiv 摘要 / 多篇第三方解读） |
| 本机状态 | **未安装、未运行、未验证其任何 CLI 命令**；本技能不依赖它 |

## 二、借鉴映射（它怎么做 → 本技能落在哪）

| 它的机制 | 它的做法 | 本技能落地处 |
|---|---|---|
| hybrid personalization（静态材料 grounding + 动态记忆） | 知识库接地 + 交互历史蒸馏成持续演化的 learner profile | 讲解挂材料出处 + `学员档案.md` / `学习摘要.md` |
| closed tutoring loop（解题↔出题互锁） | citation-grounded 解题 ↔ difficulty-calibrated 出题 | 第 3 步讲解挂出处 ↔ 第 4 步难度校准出题，错因回流 |
| 硬性分类型掌握度门 | 按类型设闸，未过不解锁 | 「掌握度闸门」小节（四类型必过项） |
| Solve 流水线（plan→investigate→solve→**verify**） | 固定 verify 阶段 + 逐步引用 | 六步闭环的判据列 + 出处纪律 |
| Quiz 两模式 | 自定义；模仿参考试卷风格后出新题 | 「出题的两种模式」 |
| Question Bank | 每题存「你的答案 / 参考答案 / 解析」并可复习 | `错题本.md`（含错因标签、复习日期） |
| 三层记忆 + Memory Graph | L1 证据 → L2 结论 → L3 综合，可反向审计 | 已落 `全能助手`·外部机制汲取 **E1（可审计记忆链）** |
| 导入安全闸 + hub-lock provenance | 来源裁决 / 防御式解包 / 剥离 `always:` / 写 provenance | 已落 `全能助手`·外部机制汲取 **E2**；本文件即一次 provenance 实践 |

## 三、未采纳（明确不搬，说明理由）

- **TutorBot 的 IM 多通道、Proactive Heartbeat 主动心跳、多用户与 admin 授权**：随其本体部署才有意义，本机不部署。
- **Book Engine（13 类 block 的「活书」）、多引擎 RAG（LlamaIndex/PageIndex/GraphRAG/LightRAG/WeKnora/Obsidian…）**：属平台能力，不是教学法；本技能只取「教与学的闭环」。
- **其在线账号/云形态**：不涉及。

## 四、失效边界

- 本技能是**教学法落地**，不提供 DeepTutor 的安装、部署、运行支持。
- 本机未验证其 CLI 命令，**不得把它的任何命令当成"本机可用"写进任何技能**（承 任务执行·13.7 E3：桩/未验证环境不构成真实承诺）。
- 若将来真的在本机装它，安装与验证记录请写回本文件第四节，并注明「已验证的命令原文 + 输出证据」。
