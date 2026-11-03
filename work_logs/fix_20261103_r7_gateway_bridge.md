# R7 组 G6c — 网关/桥接/registry 域 5 项需求接通（fix log）

日期：2026-11-03　范围：`work_logs/survey_20261103_r7_requirements_full.md` G6c 五条
约束遵守：不跑全量 pytest；冻结区不碰；R5/R6 已收口的 ssh + free_llm_com/ovhcloud_anon/nvidia_build 五条 `enabled_by_default=False` 未改回；微信两开关未碰。

---

## 项 1（24.3.1）内置代理真走通（配了模型请求即走代理）

**现状**：L3 云端路径 `services/llm_gateway.py:494-498 _call_l3_one` 已在
`proxy.enabled && proxy.use_for_llm` 时 `httpx.Client(proxy=...)` 挂载代理。
**真实缺口**：免费云端渠道 `services/free_model_router.py` 两处 `openai.OpenAI(...)`
（探活 `_probe_one`、出站 `_call_once`）直接构造 client，**绕过了用户配置的代理**
——OpenRouter/NVIDIA NIM 等免费请求不走代理。

**改动**：
- `services/free_model_router.py` 新增 `_openai_client(api_key, base_url, timeout)` helper：
  读 `proxy.enabled/proxy.use_for_llm`，启用且目标不是 localhost/127.0.0.1 时
  用 `httpx.Client(proxy=...)` 注入 `http_client`（与 L3 同口径）；本地 Ollama 直连不走代理；
  代理构造异常静默回退直连，不阻断路由。
- `_probe_one`(:1540) 与 `_call_once`(:1625) 两处改用该 helper。

**备份**：`services/free_model_router.py.bak_20261103_r7`
**SHA256**：改前 `CBED6BA635F5FB389EFA90E657112A472F34DD81AC67C4DD6C0587311CF62817`
→ 改后 `9D873204986EDEEDA075370E9B1DD221E02C0CEB0EDE133C331E0E1CACFC0207`

**验证证据**（`work_logs/_r7_g6c_verify.py [3]`）：
`proxy.enabled=True/use_for_llm=True` 时 `_openai_client(...)` 返回 client 注入了
`_client`（httpx 代理 client）；localhost base_url 不走代理。✅

---

## 项 2（R3.3-23）confidence_cap 接进运行时置信计算链

**现状**：纯函数 `services/confidence_cap.py` 完整；
`services/evidence_engine/confidence.py:60 calibrate(n_eff=...)` 接受 `n_eff` 并叠加
P-01 硬封顶，**但仅当 n_eff 非 None**。`services/evidence_engine/engine.py:67`
调 `calibrate(...)` **没传 n_eff** → P-01 硬封顶运行时从未生效（证据稀少仍虚高 99%）。

**改动**：
- `engine.py` 顶部 `from services.confidence_cap import effective_n, time_decay_weight`。
- 新增静态方法 `_effective_n_eff(ordered)`：按每条消息相对最新消息的年龄做
  90 天半衰期指数衰减加权，求和得 `n_eff`；无 dt/空列表返回 None（向后兼容）。
- `calibrate(...)` 调用补 `n_eff=self._effective_n_eff(ordered)`。

**备份**：`services/evidence_engine/engine.py.bak_20261103_r7`
**SHA256**：改前 `19317D368574E4691BA2022C34DE1CA87980143C301CAF8807241492CC8D286F`
→ 改后 `2E4A5AA5D625C21D71123D3277F34EF7D395BF6D42440AFFEF2BD5BDE787FF50`

**验证证据**（`[1]`）：`engine` 源码含 `n_eff = self._effective_n_eff(ordered)` 与
`n_eff=n_eff`；三条消息（0/30/90 天）算得 `n_eff=2.29<5`，`apply_evidence_cap(99,2.29)`
压到 `capped=0.0`（诚实区间）。既有 `tests/test_confidence_cap.py + test_evidence_engine.py`
全绿（见末节）。✅

---

## 项 3（R3.3-30/31/32）free_model_router 错误分级 / 启动探活 / cooldown 落表

**勘察结论：三项运行时已接好（半实现实际已闭环），不强行改代码。** 证据：
- **错误分级**：`_classify_exc`(:1297) 按 status 分 5xx/429/401_403/network；
  chat 循环(:1667-1696) 按 outcome 调 `_record_success/_record_429/_record_5xx/_record_auth_fail`。
- **启动探活**：`llm_gateway.py:558 get_free_router()` 创建后立即 `probe_all()`（5s 预算），
  `settings_dialog` 刻意不触发避免 UI 联网阻塞；`probe_one` 探活结果写 `_alive`。
- **cooldown 落表**：`_cd`(5xx 熔断 30s 翻倍封顶 5min) + `_cd429`(429 分级 2min/10min/1h/24h)
  持久化到 `data/free_router/router_state.db`；`_eligible()`(:1446) 硬闸过滤
  disabled/dead/cooled_down/cd429/四维限流。

**与本批唯一相关改动**：免费 client 的代理挂载已并入项 1（不另起改动）。
**验证证据**：`tests/test_free_model_router_resilience.py` 全绿（见末节）。
**结论：登记为"已接好"，无代码缺口。**

---

## 项 4（R3.3-77）桥接层补注册 网关↔桥、U_psy↔桥 两对

**现状**：`build_bridge_network()` 已注册 10 桥（TaskAffection/TaskCompass/AffectionPet/
LoyaltyPet/MemoryTask/PortraitScript/RelationshipTask/FamilySystem/MilestoneTask/TraumaPortrait），
但**网关路由结果、U_psy 心理/欺骗风险两对未回流桥网**。

**改动**（严格不动既有桥文件，新增独立文件 + 注册区 try/except 容错）：
- `services/bridges/events.py`：新增事件 `GATEWAY_ROUTED="bridge_gateway_routed"`、
  `PSY_DECEPTION_RISK="bridge_psy_deception_risk"`，并登记 payload schema
  （required: person_id / person_id+risk_level）。
- **新建** `services/bridges/gateway_route_bridge.py`（`GatewayRouteBridge`）：
  订阅 GATEWAY_ROUTED → 清洗出 provider/model/routed_via/ok/latency → 投桌宠表现
  （metric="gateway"，ok=idle/失败=concern）+ 仲裁可观测软写。
- **新建** `services/bridges/psy_risk_bridge.py`（`PsyRiskBridge`）：
  订阅 PSY_DECEPTION_RISK → score 钳 0~100、risk_level 归一；medium/high 才投桌宠警示
  （high=alert/medium=concern），low 静默去噪。
- `services/bridges/__init__.py`：import + `__all__` + 在注册区（TraumaPortrait 之后）
  两个 try/except 挂载，单桥失败不炸既有桥网。

**备份**：`services/bridges/events.py.bak_20261103_r7`、`services/bridges/__init__.py.bak_20261103_r7`
（两个新桥为新建文件，无改前基线）
**SHA256**：
- events.py 改前 `9DBB9A568962DD6BBF3149E3D2CDFF19CF9DE1132A4B380B2D75351E962C1CA4`
  → 改后 `C2CED2A4DE496DD80A30F00DA3559072CE96E9F1FD7477B0049E78057C702DF7`
- __init__.py 改前 `B6BD8311996A005775504EE3B8A71665A0EC35993D304E841BFAD91C0F0F5C0D`
  → 改后 `CC80666BCC88293F5630E97819109668BF22948FF7BA307AD97DD79FE5D4A083`
- gateway_route_bridge.py(新) `9C3A98FFC30D199B63EE29DD3DD16626E9DC4272AB675700B4D2C20E0657FB56`
- psy_risk_bridge.py(新) `B1B1B3908A3E29735A4A6C5E6CD777A742712C6DA5FF525AF183D6CCBA32721C`

**验证证据**（`[2]`）：两事件已入 `PAYLOAD_SCHEMAS`；两桥用 FakeBus 实例化 setup 后
成功订阅对应事件；触发 GATEWAY_ROUTED 与 high PSY_DECEPTION_RISK 各产出桌宠事件
（metric=gateway / metric=psy_risk, emotion=alert）。`import services.bridges` 干净通过。
既有 `tests/test_bridges.py + test_bridges_r3380.py + test_loyalty_pet_bridge.py` 全绿。✅

---

## 项 5（R3.3-33）六种杀猪盘模式时序链补全

**现状**：`deception_detector.py` 已有 detect_anomalies（sudden_warmth/sudden_cold/模式转变）、
detect_slip_events、detect_unwarranted_attention（超前承诺+短期索取），但**未把信号归并到
六种杀猪盘模式、未给每模式的 detect→advice→followup 时序链**。

**改动**（纯确定性新增，不改既有检出逻辑）：
- 词表新增：`INVESTMENT_KEYWORDS`（投资引导）、`URGENT_MONEY_KEYWORDS`（紧急要钱）、
  `OFFLINE_MEET_KEYWORDS`（线下见面反证）。
- 新增 `_count_hits()` 与 `_scam_mode_chain(msgs, anomalies, unwarranted, events, temporal)`：
  对六模式（快速情感推进/经济索取/拒线下见面/投资引导/紧急要钱/失联）各产出
  `{mode, detected, evidence[], advice, followup}` 四段式；
  `analyze()` 返回新增 `"scam_mode_chain"` 字段（含 detected_count/unwarranted_score）。

**备份**：`services/deception_detector.py.bak_20261103_r7`
**SHA256**：改前 `1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D`
→ 改后 `DC226734CFEE5B938CA81579327434B5D4C1C47CC16BBA80510613B4CB6FFBE2`

**验证证据**（`[4]`）：构造含"我养你嫁给我 / 带你理财充值 / 紧急出车祸转钱"的消息，
`_scam_mode_chain` 检出 投资引导 / 紧急要钱 / 快速情感推进 均 detected=True，六模式每条都有
advice+followup（detected_count=5）。既有 `tests/test_deception_detector.py + test_scam_patterns.py` 全绿。✅

---

## 汇总验证输出

- `work_logs/_r7_g6c_verify.py`：`=== R7 G6c 验证全部通过 ===`（[1][2][3][4] 全过）。
- 定向 pytest（非全量）：
  - `tests/test_confidence_cap.py + test_evidence_engine.py + test_free_model_router_resilience.py` → **36 passed**
  - `tests/test_bridges.py + test_bridges_r3380.py + test_deception_detector.py + test_scam_patterns.py` → **54 passed**
  - `gateway/tests/test_router.py` 因既存 `from tests.conftest import make_req` 导入错误无法收集
    （与本批改动无关，是 conftest 路径问题，未触碰）。

## 交付物清单
- 改动文件（7）：`evidence_engine/engine.py`、`free_model_router.py`、
  `bridges/events.py`、`bridges/__init__.py`、`bridges/gateway_route_bridge.py`(新)、
  `bridges/psy_risk_bridge.py`(新)、`deception_detector.py`
- 改前备份（5）：对应 `.bak_20261103_r7`
- 验证脚本：`work_logs/_r7_g6c_verify.py`
- 本 fix log：`work_logs/fix_20261103_r7_gateway_bridge.md`
