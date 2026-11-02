# 微信取密钥全链路 —— 取密钥环节验收报告（2026-10-30）

范围：补齐 WechatDbDecryptor / WechatMemoryDumper 的 `availability_check()` 契约；
演练内存 dump 读取权限；打通「登录窗口出现 → 自动只读全进程内存 dump」链路并离线验证。
本环节**不做 DLL 注入、不点微信 GUI、不打印/不落盘明文密钥**。

工程根：`F:\LoveAI_Portable\LoveAI-v2` ｜ 解释器：`.venv\Scripts\python.exe`（3.14.7，PySide6）

---

## 1. 补的两个契约方法

| 类 | 文件 | 新增方法 | 探测内容 |
|---|---|---|---|
| `WechatDbDecryptor` | `tools\wechat_db_decryptor.py` | `availability_check()`（+`set_store_root()`） | ①解密引擎(sqlcipher3/cryptography)可导入；②本地加密库(.db)存在；③微信进程在跑（key 可得性代理） |
| `WechatMemoryDumper` | `tools\wechat_memory_dumper.py` | `availability_check()`（+`_has_se_debug_privilege()`） | ①Weixin/WeChat.exe 是否在跑；②IsUserAnAdmin / SeDebugPrivilege 是否启用；③能否 `OpenProcess(PROCESS_VM_READ\|QUERY_INFORMATION)`（不读内存） |

契约口径与既有服务一致：返回 `{"available": bool, "reason": str}`，全程只读、无副作用。
改前已备份：`tools\wechat_db_decryptor.py.bak_20261030`（8565B）、`tools\wechat_memory_dumper.py.bak_20261030`（1262B）。

**重要如实说明**：`availability_check` 只探测「前置条件」，**不真正提取密钥**（重活在 `run_full_pipeline`）。
`available=True` 仅表示「解密链路前置齐备、可发起取密钥」，不等于已拿到明文 key。

## 2. path6 等价盘点结果

运行 `_wx_verify\path6_inventory.py`，输出存档 `_wx_verify\path6_out_after.txt`。

| 方法 | 改前 | 改后 |
|---|---|---|
| A01_self_decrypt (WechatDbDecryptor) | contract_missing（AttributeError） | **available=True**：引擎=sqlcipher3，本地.db就位，微信pid=7964在跑 |
| A02_memory_dump (WechatMemoryDumper) | contract_missing（AttributeError） | **available=True**：微信pid=7964在跑，OpenProcess(vm_read)成功（管理员=False, SeDebug=False） |

- 真实可用数：3 → **5**（新增 A01、A02）。
- 剩余不可用 2 个均为合理不可用，**非契约缺失**：E01_backup（adb 未连手机）、F01_hook（有封号风险，需用户确认）。
- A01/A02 真实调用**不再 AttributeError**。

## 3. 权限演练（#22）

脚本 `_wx_verify\drill_dump_perm_20261030.py`，逐步记录 `_wx_verify\drill_dump_perm_out.txt`。
目标主窗口 PID = **7964**（Weixin.exe，安装目录 `F:\Weixin\Weixin.exe`）。

| 步骤 | 结果 |
|---|---|
| Weixin.exe 是否在跑 | **在跑**：5 个主进程（7964/9884/16192/22660/23404）+ 若干 WeChatAppEx.exe |
| IsUserAnAdmin | **False**（非管理员） |
| SeDebugPrivilege 已启用 | **False** |
| OpenProcess(PROCESS_VM_READ\|PROCESS_QUERY_INFORMATION) | **成功**（handle=0x22c） |
| EnumProcessModules（psapi） | **成功**，68 个模块，主模块 Weixin.exe，基址 0x7ff7a7ee0000 |
| ReadProcessMemory（从基址读 64 字节） | **成功**，读到 64 字节，前 16 字节 `4d5a7800010000000400000000000000` = **MZ PE 头** |

**核心结论**：本机当前**非管理员、SeDebug 未启用**，仍能对同用户微信进程做只读 OpenProcess /
EnumProcessModules / ReadProcessMemory（读到真实 MZ 头）。即「只读内存 dump」在本机**无需提权即可做**；
权限不足时本演练只记录错误码，未硬试、未提权。

## 4. 登录窗口自动抓取监视器（#24）

新模块 `services\wechat_login_window_monitor.py`，类 `WechatLoginWindowMonitor`：
- `start()` / `stop(timeout)` / `status()` 接口，后台 daemon 线程轮询。
- 检测器默认复用 `wechat_key_controller` 的 `find_main_wechat_pid()` + `window_readiness()`，
  仅当 `at_login==True`（确证登录窗）才触发；`at_login=None`（未知）不臆造触发。
- **上升沿触发**：窗口从无到有才 dump 一次；窗口消失自动复位，下次登录窗再出现可再触发。
- dump 动作为只读 MiniDump（`dbghelp.MiniDumpWriteDump`，`MiniDumpWithFullMemory`），
  写到 `data\wechat_decrypted\dump\`，**不注入、不点 GUI**。
- 同步把 `tools\wechat_memory_dumper.dump_process_memory()` 从空壳升级为真实 MiniDumpWriteDump。

离线验证脚本 `_wx_verify\drill_login_monitor_20261030.py`（**未真的去点微信登录**）：

| 用例 | 结果 |
|---|---|
| 负对照：真实检测器对当前「已登录」微信 | present=**False**，不误触发 ✅ |
| 正例：假检测器模拟窗口从无到有 | 监视器 **trigger_count=1**，on_dump 回调收到 1 条，**自动触发 dump** ✅ |
| dump 产物 | 真实生成 `data\wechat_decrypted\dump\weixin_login_pid7964_20261030_014546.dmp`（243.5MB），前 4 字节 `77,68,77,80` = **MDMP** 合法 MiniDump ✅ |

说明：模拟触发时微信恰好在跑，故 dump 实际写到了当前主进程 7964（32MB RSS，全内存 dump 落盘 243.5MB）。
真·全新登录时，监视器在检测瞬间用 `find_main_wechat_pid()` 锁定「当时拥有登录窗的那个 PID」，
不会写死 7964。

## 5. 红线遵守与边界

- 未做任何 DLL 注入 / frida / chatlog；未点微信登录、未启动微信 GUI（仅只读枚举进程/窗口）。
- 未写微信数据目录；`E:\xwechat_files` 全程只读；密钥未明文打印、未明文落盘。
- 未碰 `services\wechat_oneclick.py`、`wechat_importer.py`、`wechat_db_reader.py`（另一代理在改）。
- C 盘无写入；`knowledge/` 只读。

## 6. 遗留（如实记录，非本环节范围）

- 本环节只打通「触发 + 只读 dump 落盘」，**未从 .dmp 里切出明文 key**（下游阶段）。
- `at_login` 的真实判定依赖 `window_readiness`/UIA；本机未对「全新微信冷启动登录页」做端到端实测
  （任务禁止操作微信 GUI），只做了离线「模拟窗口出现」验证。
- A01 的 `.db` 计数为 bounded 扫描（命中即停），仅用于可用性判定，非全量盘点。

## 产物清单（绝对路径）

- 修改：`F:\LoveAI_Portable\LoveAI-v2\tools\wechat_db_decryptor.py`
- 修改：`F:\LoveAI_Portable\LoveAI-v2\tools\wechat_memory_dumper.py`
- 备份：`...\tools\wechat_db_decryptor.py.bak_20261030`、`...\tools\wechat_memory_dumper.py.bak_20261030`
- 新模块：`F:\LoveAI_Portable\LoveAI-v2\services\wechat_login_window_monitor.py`
- 演练脚本/输出：`F:\LoveAI_Portable\LoveAI-v2\_wx_verify\drill_dump_perm_20261030.py`、`...\drill_dump_perm_out.txt`
- 监视器离线验证：`F:\LoveAI_Portable\LoveAI-v2\_wx_verify\drill_login_monitor_20261030.py`
- path6 改后盘点：`F:\LoveAI_Portable\LoveAI-v2\_wx_verify\path6_out_after.txt`
- dump 产物：`F:\LoveAI_Portable\LoveAI-v2\data\wechat_decrypted\dump\weixin_login_pid7964_20261030_014546.dmp`
