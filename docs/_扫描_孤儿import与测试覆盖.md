# 孤儿 import 与测试覆盖扫描

> 扫描时间：2026-10-31（只读扫描，未改任何代码）
> 扫描范围：`services/`、`app/`、`scripts/`、`plugins/`，并纳入根目录 `main.py` 与根级 `test_*.py` 作为反向引用源。
> 排除：`.venv` / `node_modules` / `__pycache__` / `.git` / `data` / `logs` / `dist` / `build` / `backups` / `knowledge` / `services/loveai_gpt/python/vendor*`（第三方 vendored）。
> 方法：用 `ast` 解析所有 `import` / `from ... import`，逐跳解析本地模块路径并核对文件是否存在；反向用"被 import 集合"求差集。
> 静态分析局限：`importlib.import_module` / `__import__` / 字符串拼名的动态加载不会被识别为"被引用"，下文已单独标注。

---

## 一、孤儿 import 清单（import 了但文件不存在）

共 **3 处**（去重后 2 个问题点），全部真实存在：

| 引用文件:行号 | import 语句 | 期望路径 | 实际是否存在 | 说明 |
|---|---|---|---|---|
| `services/task_engine.py:2464` | `from services.service_facade import MedalService` | `services/service_facade.py` | ❌ 不存在 | 实际文件在 `app/service_facade.py`，包路径写错（应为 `app.service_facade`） |
| `services/collectors/pc/p7_auto_vision.py:228` | `from services.wechat_operator import WeChatOperator` | `services/wechat_operator.py` | ❌ 不存在 | 该模块已被废弃，仅存于 `backups/dead_services/wechat_operator.py` |
| `services/collectors/pc/p7_auto_vision.py:239` | `from services.wechat_operator import WeChatOperator` | `services/wechat_operator.py` | ❌ 不存在 | 同上（同文件第二次 import） |

> 其余本地 import 均能正确解析到文件；相对 import（`from .xxx import`）已按当前包目录正确推导，无误报。

---

## 二、死代码模块（静态分析中从未被任何文件 import）

原始静态命中 133 个，经人工剔除"动态加载"和"CLI 直接运行入口"两类假阳性后，真·疑似死代码如下。

### 2.1 真·疑似死代码（顶层 services 模块，无任何静态引用）

| 模块路径 | 大小 | 说明 |
|---|---|---|
| `services/action_panel.py` | 7.3 KB | 动作面板 |
| `services/attribution_registry.py` | 5.2 KB | 归因注册表 |
| `services/baseline_surprise.py` | 6.7 KB | 基线惊喜度 |
| `services/character_file_renderer.py` | 16.0 KB | 人设文件渲染器 |
| `services/digital_human.py` | 3.6 KB | 数字人（旧） |
| `services/hf_ssh_channel.py` | 8.0 KB | HuggingFace SSH 通道 |
| `services/interaction_rhythm.py` | 4.9 KB | 交互节奏 |
| `services/level_clearing.py` | 4.0 KB | 关卡清关 |
| `services/model_race.py` | 10.9 KB | 模型竞赛 |
| `services/nontext_analysis.py` | 6.4 KB | 非文本分析 |
| `services/nontext_processing.py` | 22.0 KB | 非文本处理 |
| `services/portrait_generator.py` | 10.9 KB | 画像生成器 |
| `services/proactive_outreach.py` | 6.8 KB | 主动外联 |
| `services/psych_catalog.py` | 11.8 KB | 心理学目录 |
| `services/realtime_digital_human.py` | 5.8 KB | 实时数字人 |
| `services/realtime_feedback.py` | 11.1 KB | 实时反馈 |
| `services/superstition_playalong.py` | 11.1 KB | 迷信顺玩 |
| `services/tts_emotion.py` | 10.3 KB | TTS 情绪（旧） |
| `services/voice_emotion.py` | 18.9 KB | 语音情绪 |
| `services/wechat_login_window_monitor.py` | 6.8 KB | 微信登录窗口监听 |
| `services/_verify_wiring_20261030.py` | 2.8 KB | 一次性接线校验脚本（可删） |

### 2.2 真·疑似死代码（app 层未被引用的小部件）

| 模块路径 | 大小 | 说明 |
|---|---|---|
| `app/widgets/common/states.py` | 1.4 KB | 公共 states |
| `app/widgets/four_windows.py` | 2.5 KB | 四窗口（旧） |
| `app/widgets/immersive_voice_window.py` | 8.6 KB | 沉浸式语音窗（旧） |
| `app/widgets/onboarding.py` | 7.8 KB | 引导页 |
| `app/widgets/streaming_reply.py` | 3.2 KB | 流式回复旧控件 |

### 2.3 假阳性（不是死代码，已从死代码清单剔除）

- **`services/collectors/` 下全部通道适配器**（`pc/p1~p11`、`android/a1~a7`、`orchestration/o1~o2`、`thirdparty/t1~t4`、`ios_reserve`）：
  由 `services/collectors/registry.py:77` 通过 `importlib.import_module(mod_path, pkg)` 按 `MODULE_SPECS` 动态加载，**不是死代码**。
- **`services/loveai_gpt/python/*.py`（约 60 个）**：自研小模型的训练/蒸馏/导出/RDP/截图 CLI 脚本，作为 `__main__` 直接运行（`python xxx.py`），不被库 import，属工具脚本而非死代码。
- **`services/loveai_gpt/c/auto_compare.py`、`services/loveai_gpt/train.py`、`smoke_test.py`**：同上，训练/冒烟入口。

---

## 三、无测试覆盖模块（按优先级）

> 判定口径：在 `tests/`（244 个文件）+ 根级 `test_*.py`（34 个）中，没有任何文件 `import` 该模块。
> 注：`tests/test_module_registry.py` 仅以字符串列名做"模块存在性"断言，不算单测覆盖；`tests/test_wechat_oneclick_keygate_live.py` 用 `types.ModuleType` 替身 mock 了 `services.wechat_key_controller`，**真模块未被加载**，故仍计为无覆盖。

### P0 核心模块无测试（微信命脉 / 关系核心算法）

| 模块 | 大小 | 功能 |
|---|---|---|
| `services/wechat_service.py` | 58 KB | 微信监听+自动输入主服务（pywechat127 pure-UIA 封装，支持微信 4.1+）——产品命脉 |
| `services/wechat_key_controller.py` | 77 KB | 微信密钥"一键获取"控制器（ctypes 直调 DLL，微信生命周期编排）——全工程最大单文件 |
| `services/relation_metrics.py` | 44 KB | 关系指标确定性计算层（零 LLM，外部算法借鉴落地）——关系核心算法 |
| `services/calibration_runner.py` | 33 KB | 校准闭环演示/批处理包装 |
| `services/commitment_model.py` | 24 KB | Rusbult 投资模型承诺结构层（零 LLM） |

### P1 重要模块无测试

| 模块 | 大小 | 功能 |
|---|---|---|
| `services/mood_service.py` | 18 KB | 心情状态服务（标签/情绪模式/聊天捕获/趋势） |
| `services/cycle_service.py` | 18 KB | 生理周期服务 |
| `services/llm_providers.py` | 8.1 KB | 对话 LLM Provider 抽象层 |
| `services/wechat_adapters/adapter_41.py` | 13 KB | 微信 4.1 适配器（核心版本适配） |
| `services/wechat_adapters/adapter_3x.py` / `base.py` / `factory.py` | 2.7–3.7 KB | 微信 3.x 适配器 + 适配器基类与工厂 |
| `services/edge_tts_service.py` | 2.4 KB | edge-tts 异步语音合成封装 |
| `services/stt_service.py` | 7.1 KB | 本地语音识别（STT）服务 |
| `services/tts_providers.py` | 4.9 KB | TTS Provider 抽象 |
| `services/bridges/relationship_task_bridge.py` | 14 KB | 活关系星图/NPC ↔ 任务线双向桥 |
| `services/bridges/` 其余 8 个桥 | 2.8–7.4 KB | family_system / memory_task / milestone_task / portrait_script / task_affection / task_compass / trauma_portrait / base |
| `services/chat_importer.py` | 9.4 KB | 聊天记录导入器（不依赖密钥的数据进门路径） |
| `services/aita_diagnosis.py` | 8.9 KB | AIta 关系卡点诊断 |
| `services/fight_record_service.py` | 10.5 KB | 吵架记录与防翻旧账服务 |
| `services/indicator_bus.py` | 6.3 KB | 情感/关系指标总线（函数式统一调用） |
| `services/difficulty_router.py` | 5.9 KB | 难度分级路由 |
| `services/degrade_counter.py` | 2.0 KB | 降级计数器 |
| `app/pet_launcher.py` | 18 KB | Electron 桌宠进程拉起器（生命周期托管） |
| `app/pet_ws_server.py` | 18 KB | 桌宠联动 WebSocket 服务端 |
| `app/window_manager.py` | 15 KB | 四档窗口管理器（主窗/代聊悬浮/咨询小窗/悬浮球/状态栏） |
| `app/widgets/immersive_mode.py` | 42 KB | 沉浸式语音桌面模式（全工程最大 UI 文件） |
| `app/widgets/float_ball.py` | 17 KB | 悬浮球（双模式） |
| `app/widgets/quick_panel.py` / `status_bar.py` / `kanban_widget.py` / `digital_twin_panel.py` / `consult_mini.py` | 9–10 KB 各 | 主面板/状态栏/看板/数字人面板/咨询小窗 |
| `app/qt3d_pet/`（animations/gltf_loader/pet_view/skeleton） | 3–18 KB | Qt3D 桌宠渲染链路 |
| `services/loveai_gpt/tokenizer.py` / `model.py` / `generate.py` / `dataset.py` | 3.7–14 KB | 自研小模型核心（字符 BPE / GPT / 生成 / 数据集） |
| `services/mini_love_model/`（emotion_clf/persona_clf/reply_predictor/task_recommender/learner/io_utils/lexicon） | 1.4–9.4 KB | ⚠️ 静态看似无测试，但 `tests/test_mini_love_model.py` 经 `MiniLoveModel` 门面 lazy-import 实际已覆盖，**建议从 P1 下调至"已间接覆盖"** |

### P2 边缘模块无测试

| 类别 | 数量 | 说明 |
|---|---|---|
| `services/loveai_gpt/python/*.py` | ~60 | 训练/蒸馏/导出/RDP/截图 CLI 脚本，本就不进单测 |
| `services/collectors/` 各通道适配器（pc/android/orchestration/thirdparty/ios） | ~25 | `importlib` 动态加载的采集通道，依赖真机/DB，属集成测试范畴 |
| `app/widgets/common/*`（affection_ring/crisis_gender_panel/danmaku_label/gilded_button/radar_chart/task_card/timeline_widget） | 8 | 通用 UI 小组件 |
| `app/widgets/` 其余（profile_optimize_card/training_settings_widget/wechat_export_widget 等） | ~5 | 配置/导出类次要控件 |
| `app/pet_config.py` / `shortcuts.py` / `signals.py` / `tray.py` / `wechat_detector.py` | 5 | 桌宠配置/快捷键/信号/托盘/微信探测 |
| 其余一次性 `_verify*` / `_selftest*` 脚本 | ~10 | 自检/冒烟脚本，已有同名 `test_*.py` 兄弟文件 |

---

## 四、统计

- 扫描 Python 文件数（services+app+scripts+plugins，剔除 vendor）：**458**
- 纳入反向引用的根级入口文件：**78**
- 测试文件总数（tests/ + 根级 test_*.py）：**244**
- **孤儿 import 数：3**（2 个问题点：`services.service_facade` 包路径写错；`services.wechat_operator` 已废弃）
- 死代码模块数：**26**（真·疑似死代码：21 个 services + 5 个 app 控件；另有 ~90 个动态加载/CLI 脚本为假阳性，已剔除）
- **P0 无测试模块：5**（wechat_service / wechat_key_controller / relation_metrics / calibration_runner / commitment_model）
- **P1 无测试模块：约 40**（域服务、LLM/语音 provider、微信适配器、桥接层、桌宠与主 UI 链路、自研小模型核心）
- **P2 无测试模块：约 120**（CLI 脚本、动态加载采集通道、通用 UI 小组件、自检脚本）

---

## 五、修复建议（按风险排序）

1. **P0-紧急**：`services/task_engine.py:2464` 的 `from services.service_facade import MedalService` 改为 `from app.service_facade import MedalService`——这是运行时会直接 `ImportError` 的硬伤。
2. **P0-高**：`services/collectors/pc/p7_auto_vision.py:228,239` 引用了已删除的 `services.wechat_operator`，该 adapter 在 registry discover 时会被 `except Exception` 吞掉，建议要么补回实现，要么从 `MODULE_SPECS` 摘掉 P7。
3. **P0-高**：为 `wechat_service.py`（58KB）与 `wechat_key_controller.py`（77KB）补契约级单测——当前 wechat 命脉链路零真单测（live 测试用的是 ModuleType 替身）。
4. **P1-中**：为 `relation_metrics` / `commitment_model` / `calibration_runner` 这三个"零 LLM 确定性算法层"补单测——它们是纯函数，最易测且最该测。
5. **死代码清理**：第二节 2.1/2.2 共 26 个模块可在确认无动态引用后归档；`loveai_gpt/python/` 下 ~60 个 CLI 脚本建议统一挪入 `scripts/` 或加 `if __name__ == "__main__"` 标识，避免后续静态扫描反复误报。
