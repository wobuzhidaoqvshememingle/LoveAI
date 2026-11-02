# distill-toolkit — 技能蒸馏 / 转换工具集（2026-10-13 三包合成）

> 由原三个独立 vendored 包（book-to-skill / cangjie-skill / nuwa-skill）合成统一目录。
> 定位：把「书/文档/视频字幕/人物」蒸馏成可执行 skills 的整套工具链。
> 挂载与引用见 智能体开发 SKILL.md「知识蒸馏五件套」挂载表（D 流水线）。

## 三个模块（按共同功能合并，分工不变）
| 模块 | 子目录 | 职责 |
|---|---|---|
| 前端格式工 | `distill-toolkit/book-to-skill/` | PDF/EPUB/DOCX/MOBI/AZW/HTML/MD/RTF/TXT → 干净 markdown + 章节骨架 + glossary（二进制格式先过它） |
| 中段方法论蒸馏 | `distill-toolkit/cangjie-skill/` | 纯文本 → Capability Bundle 方法论 skills（RIA-TV++ 五阶段流水线 + 三证校验） |
| 后段人物视角补盲 | `distill-toolkit/nuwa-skill/` | 人名/主题 → "XX视角" perspective skill（六层抽取：表达DNA/心智模型/决策…） |

## 运行注意（cwd 铁律）
- **必须先 cd 进对应模块目录再跑脚本**：如 `python3 scripts/cangjie.py doctor`、`python3 scripts/extract.py --check` 中的 scripts/ 均指**模块内**的 scripts 目录，不是本库任何技能目录。
- Python 3.10+（仓颉需 PyYAML/jsonschema；book-to-skill 的 PDF/EPUB 解析库按需安装）。
