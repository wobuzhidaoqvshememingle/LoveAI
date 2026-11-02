# skills_archive — 技能异地副本（工程目录内）

**这是什么**：豆包「用户技能根」的全量副本，放在工程目录里以**抗清空**。

**为什么需要**：`.skills` / `.user_skills` 是豆包客户端管理的技能区，客户端会在初始化/同步时**按平台清单整体重写**这两个根。
本机实测（2026-10-17）：两个根都在 **03:04:18 / 03:04:32** 被重建；`.skills` 下 305 个目录"创建时间"全为当天（内容时间跨 8/06–10/17）；`.skills` 根 **20:42:55** 最后一次改动 = 一个本地自建技能目录被对齐清掉（清单里没有它）。
清单缓存位置（客户端内部）：`…\User Data\Default\saman_shell_db_storage`（内含 skills 列表，updatedAt 2026-10-17 09:00:26）。

- 活体源（会被平台动）：`%USERPROFILE%\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills`
- 本归档（平台不会动）：`<工程根>\skills_archive\2026-10-17_2125`
- 桌面另有一份 zip：`%USERPROFILE%\Desktop\我的技能库-全量最新-20261015.zip`

**本次归档实测**：24 个技能 / 989 个文件 / 33097068 字节。
逐文件校验：仅源有=0、仅归档有=0、内容不一致=0 → **一致 = True**
整体指纹(源)=`505BDBE66931F1F36462BDDC445B57D209817C079672B0E76CF372B2BA26FA79`
整体指纹(归档)=`505BDBE66931F1F36462BDDC445B57D209817C079672B0E76CF372B2BA26FA79`

**随时校验**：
```powershell
$man='<工程根>\skills_archive\2026-10-17_2125\MANIFEST_2026-10-17_2125.txt'
Select-String -LiteralPath $man -Pattern '仅源|不一致' | Select-Object -First 3   # 看清单头部的校验行
# 逐文件复算：对照 MANIFEST 里的 SHA256 列表
```

**被清后怎么还原**：
1. 把本目录里的 `<技能名>\` 逐项复制回 `…\workspace\.user_skills\`（同名覆盖即还原）。
2. 重新打开一次工作会话，让客户端重新识别技能根。
3. 若技能根本身也没了，先建 `.user_skills` 目录再复制。

**注意**：归档文件**保留原始"最后写入时间"**，"创建时间"为归档时间（复制产生，属正常）。

**遗留**：`loveai-pet-digital-human` 曾被平台清掉，已按 SHA256 从会话轨迹**字节级找回**后落回 `.user_skills`；其中 4 个文件只找到"最接近版本"、2 个是重建件（已在技能的 evidence/INDEX.md 标注）。