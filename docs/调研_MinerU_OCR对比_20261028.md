# MinerU 作为 LoveAI 微信截图 OCR 替代方案调研报告

> 调研日期：2026-10-28
> 调研对象：MinerU（opendatalab/MinerU）
> 基线方案：`services/ocr_service.py`（RapidOCR-ONNXRuntime + PIL.ImageGrab，纯 CPU，懒加载，按截屏区域识别，输出纯文本）
> 硬件背景：4GB 显存消费级 N 卡 Windows 机器，主打本地轻量化

---

## TL;DR

1. **结论：不建议替换现有 RapidOCR，也不建议并列接入。** MinerU 是为 PDF/学术文档版面解析而生的重武器，不是通用截图 OCR；它对"谁对谁说了什么"这种聊天零语义理解，输出仍是"一堆带 bbox 的文本块"，和现有方案能拿到的信息同档，但体积和依赖重一个数量级。
2. **4GB 显存机器硬刚也能跑（pipeline 后端纯 CPU），但代价是 RAM 16GB 起步、磁盘 20GB、首启加载多模型、装 torch + ray 等重型依赖**——和 LoveAI 桌宠"轻量常驻"的定位冲突。
3. **真要提升微信截图中文识别精度，正路是把 RapidOCR 升到 PP-OCRv6 对应的 onnx 版本**（MinerU 3.4 自己也是把 pipeline OCR 从 PP-OCRv5 升到 v6 换 11% 指标），而不是引入整个 MinerU。

---

## 1. MinerU 是什么

| 项 | 内容 | 来源 |
|---|---|---|
| GitHub 仓库 | https://github.com/opendatalab/MinerU | PyPI 项目链接 |
| Star 数 | 约 **8.2 万**（2026-10-25 观测值 82,449；2026-09-24 观测 80,546） | https://www.gstars.dev/repo/opendatalab/MinerU ；https://ross.abutalabs.com/products/mineru |
| 维护方 | **OpenDataLab**（上海人工智能实验室 / InternLM 团队孵化），作者 Wang Bin、He Conghui 等，机构归属 OpenDataLab（arXiv 论文致谢） | https://arxiv.org/pdf/2604.04771v1 |
| 首次开源 | 2024-07-05 | changelog |
| 定位 | **高精度文档解析引擎**：把 PDF / 图片 / DOCX / PPTX / XLSX 转成 Markdown / JSON，服务 LLM、RAG、Agent 场景。**不是通用 OCR SDK，不是截图识别工具**。 | PyPI 3.4.0 项目描述 |
| License | 原 AGPLv3，2026-04-18（3.1.0）起改为 **MinerU Open Source License**（基于 Apache 2.0 的自定义许可） | changelog 3.1.0 |
| 官方在线版 | https://mineru.net （登录可用） | https://mineru.net/ |

一句话：MinerU 是"文档版 LayoutLM + OCR + 表格/公式识别"的端到端管线，主攻学术 PDF、扫描件、合同票据这类**有版面结构的印刷文档**。

---

## 2. 当前主线版本（2026-10 现状）

**必须先分清三代架构，否则会被旧评测误导：**

| 代际 | 时间 | 架构 | 状态 |
|---|---|---|---|
| MinerU 1.x（旧包名 magic-pdf） | 2024 中 ~ 2025-05 | layoutlmv3 + detectron2 + PP-OCR + unimernet，**Windows 装 detectron2 要编译，是历史大坑** | 已 EOL，1.3.12 是末版（2025-05-24） |
| MinerU 2.x | 2025-06 ~ 2026-02 | 包名改 `mineru`，去掉 layoutlmv3/detectron2，引入 doclayout_yolo + VLM（MinerU2.0/2.5 1.2B） | 已被 3.x 取代 |
| **MinerU 3.x（当前稳定主线）** | 2026-03-29 起 | pipeline / vlm / hybrid 三后端；pipeline 后端 3.4 升级到 **PP-OCRv6**；VLM 主模型升级到 MinerU2.5-Pro-2605-1.2B | **当前生产可用主线** |
| MinerU 4.0 | 文档站已上线（四档 tier：flash/basic/standard/advanced） | 统一文档模型 + DocVortex 原生 Office 解析 | **changelog 明确标注"未发布"**，PyPI 无 4.0 包，不要当现状用 |

**当前最新稳定版：PyPI 3.4.4（2026-07-10）**；3.4.0 发布于 2026-06-18。
来源：https://pypi.org/project/mineru/3.4.0/ （Release history 表列到 3.4.4 / 2026-07-10）；https://opendatalab.github.io/MinerU/zh/reference/changelog/ （4.0 标"未发布"）。

### 2.1 两个推理后端的本质差异（关键）

| 后端 | 架构 | CPU 支持 | 最低显存 | 说明 |
|---|---|---|---|---|
| `pipeline` | 多模型串行：doclayout_yolo 版面 + PP-OCRv6 检测/识别 + unimernet 公式 + 表格结构识别 | ✅ 纯 CPU 可跑 | 4GB（GPU 加速时） | 无幻觉、快、稳；OmniDocBench v1.6 得分 86.47 |
| `vlm-engine` | 单个 1.2B 视觉语言模型端到端 | ❌ 必须 GPU | 8GB | OmniDocBench 95.39；vLLM/LMDeploy/mlx 加速 |
| `hybrid-engine` | 文本 PDF 直接抽文本 + 扫描件走 OCR/VLM | ❌ | 8GB | 折中，95.30 |

来源：https://pypi.org/project/mineru/3.4.0/ 硬件表；https://deepwiki.com/chukonu-team/MinerU_2.5/3.2-processing-backends （pipeline ✅ CPU / VLM ❌ CPU，6GB vs 8GB）。

**对 LoveAI 4GB 显存机器：只有 pipeline 后端可选；vlm/hybrid 直接出局。**

---

## 3. 硬件与依赖要求（针对 4GB 显存 Windows 机）

来源：PyPI 3.4.0 官方硬件表 + changelog。

| 项 | pipeline 后端要求 | LoveAI 机器是否达标 |
|---|---|---|
| 操作系统 | Windows / Linux / macOS（Windows 上 ray 不支持 Python 3.13，**只能 3.10–3.12**） | Windows ✅（注意锁 Python 版本） |
| 纯 CPU 推理 | ✅ 官方明确支持 `mineru -p in.jpg -b pipeline` | ✅ |
| GPU 加速最低显存 | 4GB（Volta 及以后架构） | 4GB 刚好踩线，但纯 CPU 也能跑 |
| 系统 RAM | **最低 16GB，推荐 32GB+** | ⚠️ 这是隐性门槛——桌宠常驻 + 浏览器 + 其他服务，16GB 会吃紧 |
| 磁盘 | **最低 20GB，推荐 SSD**（含模型权重） | ⚠️ 需占 20GB 盘 |
| Python | 3.10–3.13（Windows 锁 3.10–3.12） | 需核对 LoveAI 当前 Python 版本 |
| 安装命令 | `uv pip install -U "mineru[all]"` | 包本身 wheel 仅 1.5MB，但依赖会拉 torch、ray 等 |

### 3.1 依赖清单（重型程度）

从 Acknowledgments 与 changelog 可反推出 pipeline 后端依赖栈：
- **torch**（paddleocr2pytorch 路线，2026-03 起要求 torch ≥ 2.8 兼容）
- **ray**（Windows 上 Python 3.13 不支持，所以被锁版本）
- doclayout_yolo（ONNX/Torch 双后端，4.0 起可选）
- PP-OCRv6 检测 + 识别模型（paddleocr2pytorch 转的 torch 权重）
- unimernet 公式识别
- 表格结构识别模型（RapidTable / 自研有线表模型）
- pypdfium2、pypdf、pdftext（PDF 渲染，对纯图片输入其实用不上）
- fast-langdetect、magika（语言/格式探测）

**模型体积**：官方磁盘预留 20GB 是"全模型"口径；纯 pipeline + 关掉公式/表格加速的精简组合，第三方 MLX 移植版实测约 3.2GB（https://huggingface.co/raoqu/mlx-mu/raw/main/README.md）。Windows onnx/torch 原生 pipeline 模型体积**未查到官方精确数字**，但按 doclayout_yolo + PP-OCRv6 det/rec + 表格/公式模型累计，**保守估计 3–6GB**。

### 3.2 关于 detectron2 这个历史大坑

- **1.x（magic-pdf 0.6.x 时代）**：高精度 layout 模型依赖 detectron2，Windows 上要手动装 Visual Studio Build Tools + 编译，是著名噩梦（https://pypi.org/project/magic-pdf/0.6.1/）。
- **1.3.0（2025-04）起**：官方移除 layoutlmv3，改用 doclayout_yolo，**detectron2 依赖被干掉**（https://pypi.org/project/magic-pdf/1.3.7/）。
- **3.x**：进一步在 3.0.0 移除了 doclayoutyolo（AGPL）和 layoutreader（CC-BY-NC），替换为 Apache 许可的新模型。
- **结论：现在 Windows 装 MinerU 3.x 不需要再编译 detectron2**，但 torch + ray 这两个大家伙仍然要装。

---

## 4. 输出格式（能不能直接拿到"谁对谁说了什么"）

### 4.1 官方输出物

`mineru-kit parse --format zip` 一次产出：
- `markdown.md` —— 人类可读 Markdown
- `middle_json.json` —— 后处理后的有序页面 + 语义块（协议 schema=`docvortex.middle`，v2.0）
- `structured_content.json` —— 面向消费端的 dict
- `model_output.json` —— 原始模型输出（如有）
- `images/` —— 裁剪出的图/表/公式图片

来源：https://opendatalab.github.io/MinerU/zh/reference/output_files/

### 4.2 真实 JSON 片段（官方文档示例）

```json
{
  "metadata": {
    "file_suffix": "html",
    "producer": { "name": "mineru", "version": "4.0.0" }
  },
  "extensions": {
    "mineru": { "tier": "flash", "parse_mode": "txt" }
  },
  "pages": [
    {
      "page_idx": 0,
      "blocks": [
        {
          "type": "text",
          "index": 0,
          "content": [
            { "type": "text", "content": "Hello MinerU" }
          ]
        }
      ]
    }
  ],
  "is_full_document": true,
  "schema": "docvortex.middle",
  "schema_version": "2.0"
}
```

2.2.0 起 `content_list.json` 里额外加了 `bbox` 字段（归一化到 0–1000）。
**块类型（type）枚举**面向文档场景：`text / title / image / table / equation / figure / caption / footnote / list` 等。

### 4.3 关键判断：能不能拿到聊天语义？

**不能。** 理由：
1. MinerU 的 layout 类别是为"标题/正文/图/表/公式/页眉页脚"训练的，**微信聊天气泡、头像、时间戳、左右气泡区分不在它的语义类别里**——它只会把气泡里的文字当 `text` block OCR 出来，不告诉你这是"我方"还是"对方"。
2. 它的"阅读顺序"是按文档栏/段落逻辑排的，不是聊天的"时间序 + 发言人交替"逻辑。
3. 它输出的是"按页排好的文本块流"，和你用 RapidOCR 直接出纯文本，在**语义信息量上是同一档**——都需要你自己根据 bbox 的 x 坐标判断左右气泡。
4. 官方 demo、issue、第三方评测**未找到**任何人用 MinerU 跑微信聊天截图的案例。mineru.site 那篇横评（https://mineru.site/%E6%9C%AC%E5%9C%B0%E9%83%A8%E7%BD%B2/2025/05/01/course-3 ）拿微信 OCR 当对照样本测的是"猎人""飞羽觞而醉月"这类文字准确率，不是聊天版面解析。

---

## 5. 和现有 RapidOCR 方案对比

| 维度 | 现有：RapidOCR (onnxruntime) + ImageGrab | MinerU 3.4 pipeline | 谁赢 |
|---|---|---|---|
| **定位** | 通用 OCR，截屏区域→文字 | 文档版面解析，PDF/扫描件→Markdown/JSON | 场景不同 |
| **中文识别精度** | PP-OCRv4/v5 onnx 权重（RapidOCR 跟随 PaddleOCR 版本） | PP-OCRv6，OmniDocBench OCR 指标 +11%（相对 v5） | **MinerU 略优**（但 RapidOCR 也能升 v6 onnx 版，不必上 MinerU） |
| **气泡边距/粘连处理** | 检测框直接出，UI 文本没有版面模型干扰 | 会先做 doclayout_yolo 版面分析，把气泡误判为"text block"或干脆跳过；**无气泡类训练数据** | **RapidOCR 反而更直接** |
| **谁对谁说了什么** | 无（输出纯文本） | 无（输出 text block 流，需自己按 bbox x 坐标分左右） | 平 |
| **长截图/滚动截图** | 截多大识别多大，无分页概念 | 按"页"处理，长图会被当一页塞进去；官方对超长图无专门优化，但 pipeline 有 sliding-window 降峰值内存（针对 PDF 长文档） | 平，都不是为长列表设计 |
| **CPU 推理** | ✅ 纯 onnxruntime，轻 | ✅ 官方支持，但要拉 torch + ray + 多模型 | RapidOCR 轻一个数量级 |
| **显存占用** | 0（纯 CPU） | 0（纯 CPU 模式）/ 4GB GPU 加速 | 平 |
| **内存占用** | 几十 MB（onnx 模型 ~10–20MB） | **最低 16GB RAM，推荐 32GB**（多模型常驻） | **RapidOCR 碾压** |
| **磁盘占用** | ~50MB（onnx 权重） | **20GB（全模型）/ 精简 pipeline 估计 3–6GB** | **RapidOCR 碾压** |
| **首次加载耗时** | 秒级（懒加载） | 多模型串行加载，数十秒级 | RapidOCR 快 |
| **输出结构化** | 纯文本（当前实现） | middle.json / content_list 带 bbox + type + page_idx | MinerU 结构更细，但聊天场景用不上 |
| **安装复杂度** | `pip install rapidocr_onnxruntime` 一把梭 | `uv pip install "mineru[all]"`，拉 torch/ray，Windows 锁 Python 3.10–3.12，CUDA 还要单独 FAQ 排坑 | **RapidOCR 碾压** |
| **维护活跃度** | RapidOCR 跟随 PaddleOCR，更新稳定 | 极活跃：3.x 半年发了 30+ 个 patch（2026-03 到 2026-07），82k star | MinerU 社区更大 |
| **License** | Apache 2.0 | MinerU Open Source License（Apache 2.0 附加条款），商用需看条款 | 都 OK |
| **Windows 原生** | ✅ | ✅（但 ray 不支持 Py3.13） | 平 |
| **桌宠常驻友好度** | 高（轻、懒加载、随时调） | 低（重、启动慢、和 Electron/PixiJS/Live2D 抢内存） | **RapidOCR 赢** |

---

## 6. 结论与接入路径

### 6.1 结论档位：**不建议替换 / 不建议并列接入**（属于三档里的"不建议"）

理由（按权重排序）：

1. **场景错配（一票否决）**：MinerU 的核心价值是"版面分析 + 表格/公式/学术结构还原"，这些在微信聊天截图里一个都用不上。它的 OCR 内核虽然是 PP-OCRv6（比 RapidOCR 新一代），但为了用这个 OCR 内核你要拖进来一整套文档解析管线。
2. **资源占用和 LoveAI 桌宠定位冲突**：桌宠要常驻 Electron + Live2D + 本地小模型，内存预算本身就紧；MinerU pipeline 官方底线 16GB RAM / 20GB 磁盘，4GB 显存机器纯 CPU 跑还会慢。
3. **输出信息量不增量**：MinerU 给的"带 bbox 的 text block"，和 RapidOCR 给的"带 bbox 的文本行"，在聊天场景下你都得自己写"按 x 坐标分左右气泡"的逻辑——换了 MinerU 这段逻辑一行没省。
4. **Windows 安装维护成本**：torch + ray + 多版本模型缓存，每次升级都可能踩坑；RapidOCR 是 onnxruntime 单包，和 LoveAI 现有栈零冲突。

### 6.2 什么情况下才该回头考虑 MinerU

- LoveAI 未来要加"读用户上传的 PDF 合同 / 扫描版聊天记录导出 / 发票"功能——那时候 MinerU pipeline 才是对口工具。
- 或者用户接受把 MinerU 当**独立微服务**（单独 venv / Docker，HTTP API 调用），和桌宠主进程物理隔离。但即便如此，微信实时截图场景仍用不上它。

### 6.3 推荐的替代升级路径（不引入 MinerU）

如果目标是"提升微信截图中文识别精度"，正路是：

1. **把 RapidOCR 升到最新 PP-OCRv6 对应的 onnx 权重**（RapidOCR 仓库会跟进 PaddleOCR 模型），直接复用现有 `ocr_service.py` 懒加载架构，零额外依赖。
2. 针对聊天气泡做**预处理**：二值化 / 去头像区域裁剪 / 按行切分，比换引擎收益更直接。
3. 真要结构化"谁对谁说了什么"，在 RapidOCR 输出的 bbox 基础上写一层后处理：按 x 中点分左右、按 y 聚类成行、按头像位置绑定发言人——这层逻辑 MinerU 也不会替你写。

### 6.4 如果硬要接入 MinerU 的工程路径（仅备查，不推荐现在做）

- **独立 venv**：必须和 LoveAI 主环境隔离，Python 锁 3.10–3.12，`uv venv .venv-mineru && .venv-mineru\Scripts\activate && uv pip install "mineru[pipeline]"`（不要装 [all]，避免拖 vllm/lmdeploy）。
- **独立子进程 / HTTP 服务**：`mineru-api` 起本地 FastAPI，LoveAI 通过 POST 图片调，不要在主进程 import（避免 torch 拖慢 Electron 启动）。
- **关闭用不上的功能**：`enable_formula=false`、关表格识别、关图表分析，把 pipeline 退化成"纯版面+OCR"，能省一半模型和内存。
- **不要碰 vlm/hybrid 后端**：8GB 显存起步，4GB 机器直接 OOM。

---

## 7. 参考资料

1. MinerU 官方 PyPI 页（3.4.0，含硬件表、changelog、安装命令）：https://pypi.org/project/mineru/3.4.0/
2. MinerU 官方更新日志（含 1.x/2.x/3.x 全历史、4.0 未发布标注）：https://opendatalab.github.io/MinerU/zh/reference/changelog/
3. MinerU 输出文件格式（middle.json / content_list / structured_content 协议）：https://opendatalab.github.io/MinerU/zh/reference/output_files/
4. MinerU 4.0 文档站首页（四档 tier 说明）：https://opendatalab.github.io/MinerU/zh/
5. MinerU GitHub Star 观测（2026-10-25，82,449 stars）：https://www.gstars.dev/repo/opendatalab/MinerU
6. MinerU 仓库另一个 star 观测点（2026-09-24，80,546 stars）：https://ross.abutalabs.com/products/mineru
7. MinerU 2.5 论文（1.2B VLM 架构，两阶段版面+细粒度识别）：https://arxiv.org/pdf/2509.22186v2
8. MinerU2.5-Pro 论文（2026-04）：https://arxiv.org/pdf/2604.04771v1
9. Pipeline vs VLM 后端 CPU/GPU 对照表（DeepWiki）：https://deepwiki.com/chukonu-team/MinerU_2.5/3.2-processing-backends
10. MinerU 自托管显存需求第三方指南：https://nexgpu.net/en/models/mineru/
11. MLX 移植版模型体积参考（≈3.2GB）：https://huggingface.co/raoqu/mlx-mu/raw/main/README.md
12. MinerU 在线 API 文件限制（200MB / 600 页）：https://mineru.net/doc/docs/
13. OCR 工具横评（含微信 OCR 对照样本，2025-05）：https://mineru.site/%E6%9C%AC%E5%9C%B0%E9%83%A8%E7%BD%B2/2025/05/01/course-3
14. 旧版 magic-pdf 0.6.1 detectron2 编译噩梦（历史包袱，已在 1.3.0 移除）：https://pypi.org/project/magic-pdf/0.6.1/
15. magic-pdf 1.3.7 changelog（移除 layoutlmv3/detectron2 的时间点）：https://pypi.org/project/magic-pdf/1.3.7/
16. PP-OCRv6 官方文档（MinerU 3.4 pipeline 升级到的 OCR 模型）：https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv6/PP-OCRv6.html

---

## 8. 调研中"未查到"的项（如实记录）

- MinerU pipeline 后端**原生 Windows onnx/torch 模型权重精确总大小**：官方只给"磁盘 20GB 推荐"的全量口径，未查到分模型逐一大小；3–6GB 是按 doclayout_yolo + PP-OCRv6 det/rec + 表格/公式模型的经验估计，非官方数字。
- 有没有人在 GitHub issues 里专门跑过微信聊天截图：**未搜到**直接案例。
- MinerU pipeline 后端在 Windows 纯 CPU 下对一张 1080×2400 长聊天截图的实测耗时：**未查到**公开 benchmark。
- LoveAI 当前 Python 版本是否落在 3.10–3.12 兼容区间：未在本次调研中读取 LoveAI 工程配置（任务约束不改代码，也不 pip install），接入前需自行核对 `F:\LoveAI_Portable\LoveAI-v2` 的 Python 版本。
