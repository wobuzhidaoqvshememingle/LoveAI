# daily_retrain_pipeline (n8n)

本地全本地、零外部 Token 的"每日爬取 → 清洗 → 微调小模型"流水线骨架。
本目录交付：

- `daily_retrain_workflow.json` — n8n 工作流定义（Schedule + 4× Execute Command，全本地）
- 本 README — 怎么起、怎么导、怎么手动跑、怎么看日志

> **本机安装状态（2026-10-24）**：Node v22.23.2 / npm 10.9.8 已确认可用。
> 但 `npx n8n` 和 `npm install -g n8n` 在这台 Windows 机器上都因 n8n 依赖树过大
> （langchain + AWS SDK + 数百个传递依赖）长时间卡死，2 小时内未能完成安装。
> 工作流 JSON 本身已按 n8n 导出格式写好，等 n8n 可用后 **Workflows → Import from File** 即可。
> 安装慢的根因不是网络（registry 是 npmmirror），是 n8n 的依赖体积在 Windows 磁盘 IO 下解压极慢。

## 1. 环境前置

- Node.js ≥ 20（当前机器：v22.23.2，npm/npx 10.9.8）
- 不需要 Docker。n8n 通过 `npx n8n` 直接跑。
- 项目根：`C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2`

## 2. 启动 n8n

PowerShell：

```powershell
$env:N8N_PORT='5678'
$env:N8N_DIAGNOSTICS_ENABLED='false'
$env:N8N_USER_MANAGEMENT_DISABLED='true'
$env:N8N_SECURE_COOKIE='false'
$env:GENERIC_TIMEZONE='Asia/Shanghai'
npx --yes n8n start
```

第一次跑 `npx` 会自动下载 n8n（约几百 MB，npm install 阶段会有大量 deprecation 警告，正常）。
启动完成后访问：<http://localhost:5678>。
健康检查：<http://localhost:5678/healthz>（返回 `ok`）。

## 3. 导入工作流

### 方式 A：GUI 导入（推荐）

1. 打开 <http://localhost:5678>
2. 右上角 **Workflows → Import from File**
3. 选 `services/loveai_gpt/pipelines/daily_retrain_workflow.json`
4. 导入后点右上角 **Save**

### 方式 B：REST API 导入

```powershell
$body = Get-Content -Raw 'C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2\services\loveai_gpt\pipelines\daily_retrain_workflow.json'
# n8n v2.x 启用了 owner 登录，首次需要在 GUI 里建账号拿 API key；导入用 GUI 最稳。
```

## 4. 工作流节点说明（全本地，无外部 API）

| 顺序 | 节点名 | 类型 | 命令 |
|---|---|---|---|
| 1 | Daily 3am Trigger | scheduleTrigger | cron `0 3 * * *`（Asia/Shanghai） |
| 2 | Step1 Crawl Love Content | executeCommand | `python ...\python\crawl_love_content.py` |
| 3 | Step2 Clean & Append | executeCommand | `python ...\python\clean_and_append.py`（清洗后追加到 `data\training\crawled_tactics.jsonl`） |
| 4 | Step3 Finetune Small Model | executeCommand | `...\c\train.exe` |
| 5 | Step4 Smoke Test & Log | executeCommand | PowerShell 追加写 `logs\daily_retrain.log` |

**注意**：节点 2/3/4 指向的脚本/可执行文件由其他子代理负责落地，本工作流只把"调度 → 串起来"的骨架搭好。导入后请确认这些路径真实存在，否则对应节点会执行失败（失败会在 n8n Executions 里红色标出来）。

## 5. 手动触发一次

GUI 里打开工作流，点右上角 **Execute Workflow**（或单个节点上点 **Execute node**）。
执行记录在左侧 **Executions** 面板查看，成功绿色、失败红色。

## 6. 日志位置

- n8n 自身启动日志：`logs\n8n_boot.log`（本任务启动时输出）
- 流水线 smoke 日志：`logs\daily_retrain.log`（Step4 节点每次执行追加一行时间戳）
- n8n 内部 SQLite 数据库：`%USERPROFILE%\.n8n\database.sqlite`（存工作流定义和执行历史）

## 7. 关掉 n8n

- 在跑 n8n 的终端按 `Ctrl+C`。
- 或者 PowerShell：

```powershell
Get-Process -Name node -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like '*n8n*' -or $_.Path -like '*n8n*' } | Stop-Process -Force
# 兜底：确认 5678 端口释放
Get-NetTCPConnection -LocalPort 5678 -ErrorAction SilentlyContinue
```

## 8. 设计取舍 / 已知坑

- **不用 Docker**：按用户硬约束，直接 `npx n8n`。第一次冷启动 npm install 慢（几百 MB，Windows 上常见 3–8 分钟），中间全是 npm deprecation warning，不是报错。
- **不常驻**：n8n 是 web 服务，跑完一次手动 `Ctrl+C` 即可。机器不 24h 开机时别指望 schedule 真的每天 3 点跑——手动触发或配合 Windows 任务计划按需启动 n8n 再触发都行。
- **全本地零 Token**：流水线里没有任何 HTTP Request 到 OpenAI/DeepSeek/智谱/通义等外部 LLM，所有步骤都是 Execute Command 跑本地 python/exe。
- **Schedule Trigger 时区**：依赖 n8n 启动时的 `GENERIC_TIMEZONE=Asia/Shanghai`，否则 cron 会按 UTC 触发。
- **Windows 下 Execute Command**：n8n 的 Execute Command 节点在 Windows 上走 `cmd /c`，路径里有空格要双引号包；Step4 用 `powershell -NoProfile -Command "..."` 来写日志，避免引号转义地狱。
