---
name: 多端接入
description: "【多平台接入+消息桥接一体化】把Agent接入微信/飞书/钉钉/短信/邮件等平台，用户在这些平台里直接发消息就能调用skill体系。支持两种桥接模式：API模式（调用LLM API，响应快）和轮询模式（agent定期检查，零API费用）。包含云端转发程序、二维码生成、密钥管理、平台适配、错误恢复。联动：全能助手（总调度/skill规则导出）、免费Token管理（免费模型扫描）、实用工具（定时任务/进程管理）。当用户需要把Agent接入微信、接入飞书、接入钉钉、多平台消息转发、微信里用AI、ClawBot接入时使用。"
---
> 框架归位：L4·规划执行（主），L5·评判交付（次）——见 全能助手 references/shared/global-framework.md
> 按对象适配 = 横切维度（受众建模→表达适配→目标达成），所有机制默认带适配——见 全能助手 references/shared/audience-adaptation.md

# 多端接入 — 把Agent接到任何平台

> 执行本 skill 时，遵守「全能助手·上下文管理规范」（工具输出沙箱化/写脚本代替读文件/状态落盘/不强制输出简短/Token压缩引擎三档分层蒸馏）。
> 哲学底座：遵循「先格物→再致知→后践行→事上练→守良知」。

## 架构定位

- **流水线位置**：G（任务总调度）+ 基础层·消息接入层
- **输入**：用户在外部平台（微信/飞书/钉钉等）发的消息
- **输出**：Agent处理后的回复，发回对应平台
- **常见组合模式**：
  - 微信接入：多端接入(转发程序) → 全能助手(skill处理) → 多端接入(发回微信)
  - 多平台同时接入：一个转发程序，多个平台适配器
  - 免费模式：多端接入(轮询模式) + 免费Token管理(找免费模型)
- **失败兜底**：转发程序挂了→systemd/pm2自动重启；API挂了→自动切轮询模式；微信凭证过期→提醒重新扫码
- **安全注意**：密钥不进聊天记录；只认绑定的用户；只走出站请求不开公网端口；陌生人消息直接丢弃
- **重规划触发**：平台API变了→换适配器；LLM API不可用→切轮询模式；连续失败→降级为纯转发

## 核心架构

```
[外部平台] ←──收消息── [云端转发程序] ──→ [桥接层]
     ↑                                    ↓
     │                              [Agent/LLM处理]
     └────回消息──── [reply脚本] ←── [处理结果]
                              ↓
                        [主聊天同步一份]
```

**三个核心组件**：
1. **转发程序**（forwarder.py）——长期运行，收平台消息、发回复，支持多平台
2. **桥接层**——把消息传给Agent处理，两种模式：
   - **API模式**（api_bridge.py）：调用LLM API，把skill规则作为system prompt，响应快
   - **轮询模式**（poll_bridge.py）：消息写入inbox目录，agent定期检查处理，零API费用
3. **绑定机制**——二维码/链接，把用户的平台账号和Agent绑定

---

## 焚决模式：用户只说目标，Agent自主完成

**核心思想**：用户不需要知道怎么实现，只需要说"我想把你接到微信上"，Agent自己调研方案、搭建通道、写程序、生成二维码、验证连通性。

**标准焚决提示词模板**（接入任何平台都套用）：

```
我想把你接到我的[目标平台]上，让我能在[目标平台]里直接给你发消息、收到你的回复。
请按下面的思路做，每做完一步告诉我结果，需要我操作的地方停下来等我。

1、先调研方案：[目标平台]用的是什么接口？确认怎么收消息、怎么回消息。
   整个程序只走出站请求，不要开公网端口。
2、建一个由webhook触发的入口，名字叫[入口名]。
   建好后告诉我去复制Webhook URL和key，用加密弹窗让我填，不要在聊天里发明文。
3、在云端电脑上写一个小转发程序：
   收到[目标平台]消息后POST给这个入口；
   处理完以后，用reply脚本把回复发回[目标平台]，同时在主聊天里同步一份。
4、等我在[目标平台]启用插件后，生成二维码让我扫码确认，
   同时给我一个可以在[目标平台]里直接打开的备用链接。二维码5分钟有效。
5、绑定成功后，提醒我先在[目标平台]里发一句话，
   因为回复要用到这条消息带的context_token。
6、规则：只认绑定的这一个人，别人的消息不处理；
   回复一律用[目标平台]支持的格式（微信用纯文本，飞书用Markdown）。
7、最后告诉我：云端电脑重启以后，怎么把转发程序重新拉起来；
   如果遇到凭证过期，提醒我重新扫码。
```

**焚决模式7个关键设计**：

| 设计点 | 做法 | 为什么重要 |
|--------|------|-----------|
| 用户只说目标 | 不用告诉Agent具体怎么实现，Agent自己调研 | 降低使用门槛 |
| 分步汇报+等用户操作 | 每做完一步告诉结果，需要用户操作时停下来等 | 用户有掌控感 |
| 加密弹窗存密钥 | Webhook URL和key用加密弹窗填，不在聊天里发明文 | 安全，防密钥泄露 |
| 只走出站请求 | 转发程序只发POST，不开公网端口 | 安全，不需要公网IP |
| 只认绑定的一个人 | 别人发的消息不处理 | 安全，防陌生人滥用 |
| 平台适配输出 | 微信用纯文本，飞书用Markdown | 体验，不同平台渲染能力不同 |
| 重启恢复+错误处理 | 告诉用户重启后怎么恢复，凭证过期提醒重新扫码 | 可维护 |

---

## 两种桥接模式

### 模式A：API模式（响应快，推荐）

**原理**：转发程序收到消息 → 调用LLM API → 把skill规则作为system prompt → 拿到回复发回平台

**优点**：
- 响应快，和正常聊天一样（1-3秒）
- 不需要agent持续运行
- 可以用免费Token管理skill找免费模型，零成本

**缺点**：
- 需要LLM API key
- skill规则需要导出成系统提示词

**配置**：
```bash
# 环境变量
export LLM_API_BASE="https://api.openrouter.ai/api/v1"
export LLM_API_KEY="sk-xxx"
export LLM_MODEL="free/model-id"
export SYSTEM_PROMPT_FILE="/path/to/skill_system_prompt.md"
```

**流程**：
```
微信消息 → forwarder.py → api_bridge.py → LLM API → 回复 → forwarder.py → 微信
```

### 模式B：轮询模式（零API费用，有延迟）

**原理**：转发程序收到消息 → 写入inbox目录 → agent每10秒检查一次 → 处理完把回复写入outbox → 转发程序发回平台

**优点**：
- 完全用现有的skill体系，不需要API key
- 零额外费用
- skill规则不需要导出，直接用

**缺点**：
- 有5-10秒延迟
- agent需要持续运行，不能关
- 依赖agent的定时检查机制

**配置**：
```bash
# 目录结构
/tmp/multi_access/
├── inbox/          # 转发程序写入收到的消息
├── outbox/         # agent写入处理后的回复
├── bound_users/    # 已绑定的用户信息
└── logs/           # 日志
```

**流程**：
```
微信消息 → forwarder.py → inbox/msg_001.json
                                    ↓
agent每10秒检查inbox → 处理 → outbox/reply_001.json
                                    ↓
forwarder.py检查outbox → 发回微信
```

**agent端检查脚本**（poll_bridge.py）：
- 检查inbox目录有没有新消息
- 有新消息就读取，调用全能助手处理
- 处理完把回复写入outbox
- 可以用定时任务（cron）每10秒跑一次

---

## 平台适配速查表

| 平台 | 接口 | 输出格式 | 特殊注意 | 状态 |
|------|------|---------|---------|------|
| **微信** | ClawBot(iLink) | 纯文本，不用Markdown | 微信不渲染Markdown，链接直接发URL；需要先发一句话获取context_token | ✅ 已支持 |
| **飞书** | 飞书开放平台API | Markdown/富文本 | 支持卡片、表格、@人；需要企业自建应用 | 🔧 可扩展 |
| **钉钉** | 钉钉开放平台API | Markdown | 支持卡片、action按钮；需要企业内部应用 | 🔧 可扩展 |
| **短信** | 短信网关API | 纯文本，≤70字 | 超长要拆分，不能发链接；按条收费 | 🔧 可扩展 |
| **邮件** | SMTP/IMAP | HTML+纯文本双版本 | 要考虑移动端渲染；需要邮箱账号 | 🔧 可扩展 |
| **Twitter/X** | X API | 纯文本，≤280字 | 超长要发线程；需要开发者账号 | 🔧 可扩展 |
| **Telegram** | Telegram Bot API | Markdown/HTML | 支持按钮、内联键盘；需要BotFather创建bot | 🔧 可扩展 |
| **Discord** | Discord Bot API | Markdown | 支持embed、按钮、slash命令；需要Discord应用 | 🔧 可扩展 |

**核心原则**：输出格式跟着平台走，不是跟着Agent走——Agent能生成Markdown不代表平台能渲染。

---

## 安全四原则（多端接入必须遵守）

### 1. 密钥不进聊天
- 所有API key、Webhook secret、平台凭证用环境变量或加密配置文件
- 绝对不在聊天记录里出现明文密钥
- 转发程序的配置文件权限设为600（只有所有者能读写）

### 2. 只走出站
- 转发程序只发HTTP请求，不监听任何端口
- 不需要公网IP、不需要端口映射、不需要防火墙配置
- 用长轮询（getUpdates）收消息，不用webhook服务器

### 3. 身份绑定
- 只处理已绑定用户的消息
- 陌生人消息直接丢弃，不回复、不记录内容（只记录user_id用于统计）
- 绑定需要用户主动扫码或点击链接确认
- 支持解绑和重新绑定

### 4. 最小权限
- 转发程序只需要收消息和发消息的权限
- 不要申请多余的权限（比如微信的通讯录、位置等）
- LLM API key只用最低额度的，用完即删
- 定期轮换密钥

---

## 脚本使用说明

### 1. forwarder.py — 云端转发程序（核心）

```bash
# 启动微信转发
python3 scripts/forwarder.py --platform wechat --mode api

# 启动微信转发（轮询模式）
python3 scripts/forwarder.py --platform wechat --mode poll

# 查看状态
python3 scripts/forwarder.py --status

# 重启
python3 scripts/forwarder.py --restart

# 停止
python3 scripts/forwarder.py --stop
```

**功能**：
- 长轮询收平台消息
- 调用桥接层处理消息
- 把回复发回平台
- 主聊天同步一份
- 自动重连、错误恢复
- 日志记录

### 2. api_bridge.py — API模式桥接

```bash
# 测试API连通性
python3 scripts/api_bridge.py --test

# 单条消息测试
python3 scripts/api_bridge.py --message "你好"

# 查看当前用的模型
python3 scripts/api_bridge.py --model
```

### 3. poll_bridge.py — 轮询模式桥接（agent端运行）

```bash
# 检查一次inbox（可以用cron每10秒跑一次）
python3 scripts/poll_bridge.py --check

# 持续运行模式（前台）
python3 scripts/poll_bridge.py --daemon

# 查看待处理消息数
python3 scripts/poll_bridge.py --stats
```

**cron配置**（每10秒检查一次）：
```bash
* * * * * /path/to/poll_bridge.py --check
* * * * * sleep 10 && /path/to/poll_bridge.py --check
* * * * * sleep 20 && /path/to/poll_bridge.py --check
* * * * * sleep 30 && /path/to/poll_bridge.py --check
* * * * * sleep 40 && /path/to/poll_bridge.py --check
* * * * * sleep 50 && /path/to/poll_bridge.py --check
```

### 4. gen_qrcode.py — 二维码生成

```bash
# 生成绑定二维码（5分钟有效）
python3 scripts/gen_qrcode.py --platform wechat --user-id xxx

# 生成备用链接
python3 scripts/gen_qrcode.py --link-only
```

---

## 微信接入完整流程（ClawBot + iLink）

### 前置条件
- 微信版本：iOS 8.0.70+，Android 8.0.69+
- 在微信「我→设置→插件」里启用「微信ClawBot」
- 云端电脑持续运行（我们的云电脑满足）

### 第一步：启动转发程序
```bash
cd /home/user/.doubao/agent_mode/workspace/.user_skills/多端接入
python3 scripts/forwarder.py --platform wechat --mode poll
```
转发程序会自动：
1. 调研iLink接口用法
2. 启动长轮询收消息
3. 等待绑定

### 第二步：绑定微信
1. 转发程序生成绑定二维码（5分钟有效）
2. 用微信扫码确认
3. 绑定成功后，转发程序会显示绑定的用户ID

### 第三步：先发一句话激活
在微信ClawBot对话里发任意一句话（比如"你好"），转发程序会获取到context_token，之后就能正常回复了。

### 第四步：验证
- 微信里发消息，1-10秒内收到回复
- 主聊天里同步一份对话记录
- 转发程序日志显示消息处理成功

### 重启恢复
云端电脑重启后：
```bash
# 自动启动（加入开机自启）
# 或者手动启动
python3 scripts/forwarder.py --platform wechat --mode poll --resume
```

### 常见错误处理

| 错误码 | 含义 | 处理方式 |
|--------|------|---------|
| -14 | 凭证过期 | 提醒用户重新扫码绑定 |
| -1 | 网络错误 | 自动重试，指数退避 |
| 401 | API key无效 | 检查环境变量，重新配置 |
| 429 | 速率限制 | 降低请求频率，等待后重试 |
| 500 | 服务器错误 | 等待后重试，持续失败则通知用户 |

---

## 系统提示词导出（API模式用）

把我们的skill体系核心规则导出成一个系统提示词文件，API模式下作为system prompt传给LLM。

**导出位置**：`references/skill_system_prompt.md`

**包含内容**：
1. 全能助手的核心规则（七流水线、五基础层、上下文管理规范）
2. 哲学底座（阳明心学+程朱理学）
3. 安全原则（安全四原则+fail-closed）
4. 输出规范（平台适配、反AI腔、质量闸门）
5. 各领域skill的触发关键词和路由规则

**更新方式**：每次skill体系大更新后，重新导出一次。

---

## 和其他skill的联动

| 场景 | 联动谁 | 怎么联动 |
|------|--------|---------|
| 找免费LLM模型 | 免费Token管理 | API模式下，用免费Token管理扫描免费模型，自动切换 |
| 定时检查消息 | 实用工具 | 轮询模式下，用实用工具的定时任务每10秒检查inbox |
| 处理消息内容 | 全能助手 | 收到消息后，全能助手自动路由到对应领域skill处理 |
| 进程管理 | 实用工具 | 转发程序的启动、停止、重启、日志查看 |
| 密钥管理 | 全能助手(安全模块) | 密钥加密存储、定期轮换、不进聊天记录 |
| 多平台同时接入 | 多端接入自身 | 一个转发程序实例，加载多个平台适配器 |

---

## 质量保障机制

### 防消息丢失
- 收到消息先写磁盘，再处理
- 处理完的回复先写磁盘，再发送
- 发送失败自动重试，最多3次
- 所有消息有唯一ID，去重处理

### 防错发
- 只回复绑定用户
- 回复前校验user_id和context_token
- 发送失败不重试到陌生人

### 防密钥泄露
- 密钥只在环境变量和加密配置文件里
- 日志里不打印密钥（自动脱敏）
- 配置文件权限600

### 交付前5项审计
1. ✅ 转发程序能正常启动吗？
2. ✅ 两种桥接模式都测试过吗？
3. ✅ 安全四原则都遵守了吗？
4. ✅ 平台适配输出格式正确吗？
5. ✅ 错误处理和重启恢复都做了吗？

---

> **知识总量**：2种桥接模式 + 8个平台适配 + 4条安全原则 + 4个可执行脚本 + 完整微信接入流程。本SKILL.md为总纲，具体脚本在scripts/目录，系统提示词模板在references/目录。
