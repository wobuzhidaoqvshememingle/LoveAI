# 深度借鉴：PS5 原生转 + RealDeskPro 全功能

> 生成时间：2026-10-24
> 来源：PS5 游戏转原生程序（不模拟）+ RealDeskPro 国产开源远程桌面

---

## 〇、方案优先级（先定调）

| 方案 | 优先级 | 说明 |
|---|---|---|
| **远程桌面+OCR（主方案）** | **P0/P1** | 现在做。AI 读我们自己客户端窗口，OCR 识别微信内容 |
| **原生调用微信接口（备选思路）** | **P2** | 以后做。等有安全公开 API 再考虑，现在不碰 Hook dll / 破解 DB |

---

## 一、主方案：远程桌面（P0/P1，现在做）

### 核心架构（PS5 思路反推）
不模拟整个微信环境，只做"我们自己的客户端窗口"，AI 读这个窗口画面。

### RealDeskPro 借鉴清单

| # | RealDeskPro 功能 | 怎么做的 | LoveAI 怎么用 | 优先级 | 落地文件 |
|---|---|---|---|---|---|
| 1 | 远程控制（服务端+客户端） | 服务端抓帧+注入键鼠 | 已有 rdp_server/rdp_client（Tkinter） | ✅ 已有 | `python/rdp_server.py` |
| 2 | 屏幕墙 | 多客户端聚合 | LoveAI 只控一台 | 不做 | - |
| 3 | **隐私屏（只显示窗口一部分）** | 只截目标窗口区域，不截全屏 | LoveAI 只截微信聊天区域，不截联系人列表 | **P0** | `python/image_b_channel.py` 加 crop_to_rect |
| 4 | **键鼠注入不抢焦点** | PostMessage 后台注入，不抢当前窗口 | 模拟打字不打扰用户看电影 | **P0** | `python/input_pipeline.py` 改 PostMessage |
| 5 | **流式观察闭环** | 每步操作后截图确认 | 已做（safe_operation.py） | ✅ 已有 | `python/safe_operation.py` |
| 6 | 文件传输 | WebRTC data channel | LoveAI 不需要 | 不做 | - |
| 7 | 多端互联 | 服务端中转 | LoveAI 单用户 | 不做 | - |
| 8 | 网页远控 | 浏览器前端 | 以后手机远程看状态 | P2 | 暂缓 |
| 9 | 安卓控制 | 安卓 APP | 以后做手机端 | P2 | 暂缓 |
| 10 | 断线重连 | WebSocket 心跳 | 本地进程间不需要 | 不做 | - |
| 11 | 加密传输 | DTLS | 本地不需要 | 不做 | - |

### 主方案 P0 落地清单（现在做）

1. **隐私屏 crop**：`python/image_b_channel.py` 加 `crop_to_rect(img, rect)`，只取聊天区域
2. **后台键鼠注入**：`python/input_pipeline.py` 改 PostMessage（不抢焦点）
3. **流式观察闭环**：已有 safe_operation.py，扩展 fallback

### 主方案 P1 落地清单（本周做）

4. 隐私屏：只截微信聊天区域（不截联系人列表/不截全屏）
5. 双通道 fallback 写进 safe_operation.py

---

## 二、备选方案：原生调用微信接口（P2，以后做）

> **注意：现在不做。记下来等以后。**

### 思路
不是模拟整个环境，而是直接转成原生调用——就像 PS5 游戏不跑模拟器直接原生转。

### 调研（以后再做）

| 通道 | 可行性 | 说明 |
|---|---|---|
| WeChatWin.dll Hook（API Hook SendMsg/RecvMsg） | 🟡 可行但脆弱 | 微信版本更新就失效 |
| 本地 SQLite DB（SQLCipher 加密） | ✅ 最稳 | 需要提取密钥 |
| SendMessage 给输入框 | ✅ 可行 | 但仍需知道 HWND |
| COM 接口 | 🔴 微信不暴露 | 不适用 |

### 什么时候启用备选方案
- 微信出官方公开 API
- 或者远程桌面+OCR 性能不够用了（延迟 >1s）
- 或者 Hook 方法稳定了（跨多个微信版本不失效）

### 备选落地文件（以后写）
- `c/wechat/native_db.c` — SQLite 直读历史消息
- `c/wechat/native_send.c` — SendMessage 发消息
- `c/wechat/hook_recv.c` — Hook WeChatWin.dll 收新消息

---

## 三、风险与边界

| 风险 | 说明 | 应对 |
|---|---|---|
| OCR 不准 | 微信字体小/模糊 | 模板库补全（P1） |
| crop 错位 | 微信窗口布局变了 | 加位置自动检测 |
| PostMessage 输入框不生效 | 某些版本要先 SetForegroundWindow | fallback 到 pyautogui |
| 微信版本更新 | 布局变了 crop 偏 | 每版本手动调 |

---

## 四、一句话总结

**主方案 P0/P1**：远程桌面+OCR（我们已有 rdp_server/rdp_client/wechat_ocr_reader/image_b_channel/safe_operation），补隐私屏 crop + 后台键鼠注入不抢焦点。
**备选方案 P2**：原生调微信接口（Hook dll / SQLite DB / SendMessage），等以后有安全公开 API 再做。
