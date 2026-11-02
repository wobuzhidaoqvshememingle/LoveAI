
---

## 2026-10-27 06:1x B 收尾 · LiveKit 管线逐层最小可验证（8.2#8）

**执行**：`.venv python`（项目根），脚本 `docs/交接与需求/_evidence_167812/verify_taskB_final.py` SHA1 `47C97E48774BCA12A79903699CB5B1818D8ACF9E`（新建证据文件，无生产改动）。真实输出：

- L0 SDK：`livekit 1.1.20 | livekit.agents 1.8.5` 导入 ✅（注意 livekit 包无 `__version__` 属性，用 importlib.metadata 取）
- L1 adapter：`LiveKitPipelineAdapter(url=None,token=None)` → `livekit_available = True`，state=IDLE，is_running=False ✅
- L2 connect() 无凭证 → 按设计 fail-closed 抛 `NotImplementedError: livekit-agents 已安装，但未提供 LIVEKIT_URL / LIVEKIT_TOKEN；拒绝静默空连` ✅（行为正确）
- L2b 假凭证 `wss://fake.invalid:7880` → `AgentSession()` 构造失败：`There is no current event loop in thread 'MainThread'`，适配器按设计降级 `_agent_session=None` 不崩（真实集成需在 asyncio 事件循环里调）
- L3 探活（各 1 次）：`127.0.0.1:7880 = TimeoutError`（本机无 livekit-server）；`cloud.livekit.io:443 = OPEN`（官方云可达，但需注册账号拿 key）

### 三行结论
1. **骨架在**：SDK 导入✅ + adapter 实例化✅(livekit_available=True) + connect() 状态机 fail-closed✅；仅 AgentSession 真实构造需 asyncio 事件循环上下文。
2. **缺什么（用户提供）**：① livekit server 端点 `wss://host:7880`（自建）或 cloud URL；② API key/secret 或预签 room JWT token；③ 调用侧需在 asyncio loop 中调 connect。
3. **最小可验证路径**：拿到端点+key/secret 后 → 签 room token → `.venv python -c "import asyncio; from livekit import rtc; asyncio.run(rtc.Room().connect(url, token))"`，收到 `RoomConnected` 事件即真连通；本机无 7880 服务，cloud 可达但需账号。

未做：未起 livekit-server、未申请 cloud 账号、未改 voice_pipeline.py 生产行为。红线未碰。
