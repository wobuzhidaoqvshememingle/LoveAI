---
name: 内容生态解析
description: "【多平台内容生态专用解析器】专门解析豆包、抖音、微信公众号三大生态的内容——豆包分享口令、豆包短视频/对话/图片/智能体分享，抖音口令、抖音短视频/图文作品/直播分享，微信公众号文章（mp.weixin.qq.com，移动端UA绕过+Jina Reader兜底+浏览器自动化最终兜底）。普通聊天版能自动解析但工作版不会，这个技能补上这个缺口。联动：doubao-video-extract（视频提取）、网页采集（页面抓取）、音视频处理（视频下载后处理）、写作助手（内容提取后改写）、全能助手（解析后自动路由）。当用户发送豆包/抖音/微信公众号口令、doubao.com/douyin.com/mp.weixin.qq.com链接、视频/图文/文章分享时自动触发。"
---
> 框架归位：L1·信息甄别（主），L4·规划执行（次）——见 全能助手 references/shared/global-framework.md
> 按对象适配 = 横切维度（受众建模→表达适配→目标达成），所有机制默认带适配——见 全能助手 references/shared/audience-adaptation.md

# 内容生态解析 — 豆包+抖音+微信公众号三平台解析器

> 执行本 skill 时，遵守「全能助手·上下文管理规范」（工具输出沙箱化/写脚本代替读文件/状态落盘/不强制输出简短/Token压缩引擎三档分层蒸馏）。
> 哲学底座：遵循「先格物→再致知→后践行→事上练→守良知」。

## 为什么需要这个技能

普通聊天版本的豆包能自动解析豆包口令、抖音链接，但工作版本（agent模式）不会——用户发过来的链接，工作版只会当成普通文本，不会主动解析内容。

这个技能就是补上这个缺口：**用户发任何豆包或抖音生态内的链接或口令，自动识别、自动解析、自动提取内容**，不等用户说"帮我解析一下"。

## 支持的平台

| 平台 | 支持的内容类型 | 链接特征 |
|------|--------------|---------|
| **豆包** | 视频/对话/帖子/图片/智能体分享 | `doubao.com`、`v.doubao.com`、"复制打开豆包" |
| **抖音** | 视频/图文作品/直播/合集 | `douyin.com`、`v.douyin.com`、`iesdouyin.com`、"复制打开抖音" |
| **微信公众号** | 文章/图文/音频/视频 | `mp.weixin.qq.com`、微信文章分享链接 |

## 架构定位

- **流水线位置**：B（数据决策）前端·内容采集 + A（内容生产）前端·素材获取
- **输入**：豆包/抖音分享口令、短链接、视频/图文/对话/图片/智能体分享链接
- **输出**：解析后的结构化内容（标题、正文、视频信息、图片、作者、发布时间等）
- **常见组合模式**：
  - 顺序：内容生态解析(提取内容) → 写作助手(改写/总结) → 设计创作(配图)
  - 顺序：内容生态解析(视频下载) → 音视频处理(剪辑/加字幕)
  - 并行：内容生态解析 ∥ 网页采集，最后汇总
- **失败兜底**：解析失败→换第三方解析API；下载失败→换格式/降画质；链接失效→告诉用户链接已失效；抖音动态渲染抓不到→**兜底链（三级 + 第四级语音兜底）**：①general_search搜标题/作者补充 → ②**浏览器自动化渲染抓取（bu）**：`bu.navigate(短链)`→等待重定向到 note/video 页→`wait_for_load`→`get_page_text()`/`content_export()` 读渲染后正文（真实浏览器能过动态渲染，实测打通：标题/作者/发布时间/相关推荐都能拿到）→ ③仍被登录墙挡住→`interaction.request_action` 让用户接管登录或请用户截图 → ④**只有音频、无字幕（口播 / 方言）**→走「第四级兜底：语音抓不到时的下载转写链路」（下载 → 抽音 → 转写，见 第二部分 §5）。**"抓不到"不是终点，先走完四级再下结论**
- **安全注意**：不解析违规内容；用户的私人分享内容保密；商用注意版权
- **重规划触发**：连续解析失败→换解析方式；链接需要登录→告诉用户需要登录才能看

---

## 第一部分：豆包生态解析

### 1. 豆包口令解析

从豆包分享口令中提取链接和关键信息。

**口令特征**：
- 包含"复制打开豆包"、"看看【XXX】"等字样
- 包含一个短链接（可能是doubao.com短链或跳转链）
- 末尾有乱码（如`IvF:/ 05/30 R@K.jC :1pm`）

**解析步骤**：
1. 用正则从口令中提取URL（匹配`https?://[^\s]+`）
2. 去掉末尾的乱码部分
3. 如果是短链，先跟随重定向获取真实URL
4. 根据真实URL的格式，判断是视频/对话/图片/智能体哪种类型
5. 进入对应的解析流程

### 2. 豆包视频链接解析

解析豆包视频分享链接，获取视频信息和无水印下载地址。

**链接格式**：
- `https://www.doubao.com/video-sharing?video_id=...`
- `https://www.doubao.com/video-sharing?share_id=...&video_id=...`
- 豆包短链跳转到上述格式

**解析步骤**：
1. 用web.fetch抓取页面内容
2. 从页面中提取视频标题、作者、发布时间、描述
3. 提取视频播放地址（可能需要从页面JS中解析）
4. 如果需要无水印下载，调用第三方解析API：
   - `https://doubao.keyc.top/`——豆包图片/视频无水印下载
   - `https://doubao.sdtmp.com/`——豆包视频去水印
5. 返回结构化的视频信息+下载地址

### 3. 豆包对话/帖子链接解析

解析豆包对话分享、帖子分享链接，提取对话内容。

**链接格式**：
- `https://www.doubao.com/thread/...`
- `https://www.doubao.com/share?botId=...`（智能体对话分享）

**解析步骤**：
1. 用web.fetch抓取页面内容
2. 提取对话标题、参与方、发布时间
3. 提取对话正文（可能需要从页面的JSON数据中解析）
4. 如果是多轮对话，按时间顺序整理
5. 返回结构化的对话内容

### 4. 豆包图片分享解析

解析豆包图片分享链接，提取原图。

**链接格式**：
- 豆包图片生成后的分享链接（通常是thread或share格式）
- 可能包含多张图片

**解析步骤**：
1. 用web.fetch抓取页面内容
2. 提取图片标题、生成提示词、发布时间
3. 提取原图URL（无水印版本）
4. 如果有多张图，全部提取
5. 返回结构化的图片信息+原图URL列表

### 5. 豆包智能体分享解析

解析豆包智能体分享链接，提取智能体信息。

**链接格式**：
- `https://www.doubao.com/share?botId=...`

**解析步骤**：
1. 用web.fetch抓取页面内容
2. 提取智能体名称、描述、头像、作者
3. 提取智能体的功能介绍、使用场景
4. 返回结构化的智能体信息

---

## 第二部分：抖音生态解析

### 1. 抖音口令解析

从抖音分享口令中提取链接和关键信息。

**口令特征**：
- 包含"复制打开抖音"、"看看【XXX的作品】"等字样
- 包含一个短链接（通常是`v.douyin.com/xxx/`）
- 末尾有乱码（如`r@R.Kj 11/09 pDh:/ :4pm`、`IvF:/ 05/30 R@K.jC :1pm`）

**解析步骤**：
1. 用正则从口令中提取URL（匹配`https?://[^\s]+`）
2. 去掉末尾的乱码部分（乱码通常是`字母@字母.字母 数字/数字 字母:/ :数字pm/am`格式）
3. 如果是短链（`v.douyin.com`），先跟随重定向获取真实URL（通常是`www.iesdouyin.com/share/video/...`或`www.douyin.com/video/...`）
4. 根据真实URL的格式，判断是视频/图文作品/直播/合集哪种类型
5. 进入对应的解析流程

### 2. 抖音视频链接解析

解析抖音视频分享链接，获取视频信息和无水印下载地址。

**链接格式**：
- `https://v.douyin.com/xxx/`（短链，最常见）
- `https://www.iesdouyin.com/share/video/xxx/`（分享页）
- `https://www.douyin.com/video/xxx`（视频页）
- `https://www.douyin.com/discover?modal_id=xxx`（发现页）

**解析步骤**：
1. **短链重定向**：如果是`v.douyin.com`短链，先用web.fetch跟随重定向，获取真实URL
2. **抓取页面**：用web.fetch抓取真实页面内容
3. **提取基础信息**：从页面中提取视频标题、作者、发布时间、描述、点赞数、评论数、转发数
4. **处理动态渲染问题**：
   - 抖音页面是动态渲染的，web.fetch经常抓不到完整正文
   - 如果只抓到标题，抓不到正文：用`general_search`搜视频标题+作者名，补充完整内容
   - 如果是图文作品，描述里通常包含完整文字内容，重点提取描述
5. **无水印下载**（如果用户需要）：
   - 第三方解析API：`https://douyin.wtf/`、`https://www.douyinpdf.com/`等
   - 注意：第三方API可能不稳定，多备几个
6. 返回结构化的视频信息+下载地址

**抖音解析的特殊技巧**：
- **图文作品**：抖音图文作品的文字内容通常在视频描述里，web.fetch能抓到描述，重点提取
- **视频作品**：视频内容是动态的，web.fetch只能抓到标题和描述，抓不到视频画面里的文字；如果需要视频里的文字内容，需要下载视频后用doubao-video-extract做字幕提取
- **评论区**：抖音评论区也是动态渲染的，web.fetch抓不到；如果需要评论区内容，告诉用户"评论区内容需要登录后才能看，你可以截图给我"
- **作者主页**：作者主页是动态渲染的，web.fetch只能抓到作者名和简介，抓不到作品列表

### 3. 抖音图文作品解析

解析抖音图文作品（多图+文字），提取图片和文字内容。

**链接格式**：
- 和视频链接格式一样，但内容类型是图文（通常标题或描述里有"图文"字样，或者页面里有多张图片）

**解析步骤**：
1. 短链重定向→抓取页面
2. 提取图文标题、作者、发布时间、描述（描述里通常包含完整文字内容）
3. 提取所有图片的原图URL（无水印版本）
4. 如果文字内容在描述里不全，用general_search搜标题+作者补充
5. 返回结构化的图文信息+图片列表+完整文字内容

### 4. 抖音直播分享解析

解析抖音直播分享链接，获取直播信息。

**链接格式**：
- `https://v.douyin.com/xxx/`（短链跳转到直播页）
- `https://live.douyin.com/xxx`（直播页）

**解析步骤**：
1. 短链重定向→抓取页面
2. 提取直播标题、主播、开播时间、观看人数
3. 如果直播已结束，提取回放信息
4. 返回结构化的直播信息

**注意**：直播内容是实时的，web.fetch只能抓到直播信息，抓不到直播画面内容；如果需要直播内容，需要录屏或下载回放。

### 5. 第四级兜底：语音抓不到时的下载转写链路

**什么时候用（触发条件）**

三级兜底链（见「架构定位·失败兜底」的 ① 搜索补充 → ② 浏览器渲染抓取 → ③ 用户接管登录/截图）全部走完，且出现下面这组信号时，走本链路：

- `web.fetch` / `bu.get_page_text()` 只能拿到**标题 + 话题（# 标签）+ 少量描述**，**抓不到口播内容**；
- 页面**没有字幕、也没有正文文字**（纯语音口播、只有画面和说话声、方言讲解）；
- 用户要的正是"视频里到底说了什么"（逐字稿 / 语音内容 / 口播文案）。

判据很硬：**页面无字幕 + 无正文 + 用户要语音内容** → 不要让用户截图收场，往下走完这条链路。

**实测基线（2026-10-15 本机真实跑通，可照此复现）**

| 项 | 实测值 |
|---|---|
| 样例短链 | `https://v.douyin.com/kYnzc9iFQ2k/` |
| 解析出的真实页 | `https://www.douyin.com/video/7696841876153863478` |
| 视频 ID | `7696841876153863478` |
| 下载文件 | `%USERPROFILE%\Downloads\douyin_7696841876153863478.mp4`，2,296,366 B，`state: completed` |
| 抽出音轨 | wav，1,020,234 B |
| 最终产物 | 三合一智能纪要文档（逐字稿 + AI 笔记 + 思维导图） |

**六步操作链路**

**第 1 步 · 短链解析**：`v.douyin.com` 短链先重定向一次，拿到真实页 `https://www.douyin.com/video/<视频ID>`，把视频 ID 记下来——后面下载文件名、找产物都用它。

**第 2 步 · 取真实播放直链（本链路的关键突破）**：走 `browser-use-automation` skill（`computer_use_tool`，`plane="bu"`），在真实浏览器里读 DOM 的 `<video><source>` 地址：

```
bu.navigate("https://v.douyin.com/kYnzc9iFQ2k/")
bu.wait_for_load()
bu.js("JSON.stringify(Array.from(document.querySelectorAll('video source')).map(function(s){return s.src}))")
```

返回 4 条地址，**取第 1 条**：形如 `https://v26-weba.douyinvod.com/...&mime_type=video_mp4&__vid=<id>` 的 CDN 签名直链。

- ⚠️ **坑**：`bu.js` 的返回值必须 JSON 可序列化，直接返回数组/对象会报 `page evaluation result must be JSON serializable`。**必须用 `JSON.stringify(...)` 包一层**，拿到字符串再解析。
- ⚠️ **时效**：这条直链带签名时效，拿到后要**尽快**下载，过期就回第 2 步重取。
- **为什么走这条路**：浏览器自带登录态与签名，**绕开了 yt-dlp 的 cookies 问题**，也不需要向用户索取 cookies（敏感材料，不要要）。

**第 3 步 · 下载**：

```
bu.download(url, filename="douyin_<视频ID>.mp4", timeout=120)
```

实测 `state: completed`，2,296,366 B，默认落在 `%USERPROFILE%\Downloads\`。

**第 4 步 · 抽音轨（不需要 ffmpeg）**：本机**没有 ffmpeg、也不需要**——用官方 `doubao-video-extract` 自带的 PyAV 转换脚本（本机 PyAV 19.0.1 已有）：

```
python "%USERPROFILE%\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.skills\doubao-video-extract\scripts\convert\convert_video_to_audio.py" "%USERPROFILE%\Downloads\douyin_<视频ID>.mp4" --format wav --overwrite --output-dir "%USERPROFILE%\Downloads"
```

（脚本位于官方 skill 根：`<skill根>\doubao-video-extract\scripts\convert\convert_video_to_audio.py`；支持 `input_file` 位置参数 + `--format {mp3,wav}` / `--overwrite` / `--output-dir`。）

- ⚠️ **坑**：首次执行会报 `Audio conversion failed: No module named 'numpy'`，并且**只留下一个 44 字节的空 wav**——那不是产物，是失败后的空壳，**别拿它去转写**。
- ✅ **解法**：`python -m pip install numpy`。装完（numpy 2.5.4）即成功，产出 1,020,234 B 的真实 wav。
- 本机 Python 3.13.13，一律用 `python`：**没有** `python3`、**没有** `py`、**没有**独立 `pip` → 装包写 `python -m pip install <包名>`。

**第 5 步 · 上传拿云端 URL**：用 `FileBatchUpload` 把 wav 传上去，拿回云端 URL（形如 `https://aka.doubaocdn.com/s/rH4E2qFq4B`）。`analyze_audio` **只吃云端 URI/URL，传不了本地路径**，这一步不能省。

**第 6 步 · 转写**：`analyze_audio(audio_uri)` → 产出**三合一智能纪要文档**（逐字稿 + AI 笔记 + 思维导图），返回 `title` / `docToken` / `docUrl`。

**产物是什么 · 怎么交付**：产物就是那份**智能纪要文档**。转写完必须把**文档链接（`docUrl`）交付给用户**，不能只复述内容；逐字稿以文档里的为准，需要总结/改写再路由给写作助手。

**为什么默认不用 yt-dlp**：本机 `yt-dlp.exe`（2026.08.19，在 `...\sandbox_runtime\bases\d0ace100fdff5b2d247847aca1e3d83b\python\Scripts\yt-dlp.exe`）**认得抖音但拿不到内容**——拿到视频 ID 后直接报 `ERROR: [Douyin] <id>: Fresh cookies (not necessarily logged in) are needed`。官方 `doubao-video-extract` 的 `scripts/downloader/` 下有 bilibili / kuaishou / tiktok 等，**唯独没有 douyin**。所以抖音下载走"浏览器取播放直链"这条正路。**不要向用户索取 cookies。**

**备案：其他下载路子（未实测，仅作备选）**

- `Evil0ctal/Douyin_TikTok_Download_API`
- `JoeanAmier/TikTokDownloader`（AIOHTTP；覆盖主页/视频/图集/收藏/直播/原声/合集/评论/搜索/热榜）
- `Johnserf-Seed/TikTokDownload`（abogus 接口，去水印）
- PyPI 包 `douyin-tiktok-scraper`

以上均为外部开源项目，**本次未实测其可用性，也未核实 star 与维护状态**，只作备选，不要当成已验证方案向用户承诺。

**语音转写怎么选（重点 · 含粤语规则）**

> **判断规则（硬性）**：本用户**经常发粤语 / 方言内容**。**粤语或方言视频优先选 SenseVoice / FunASR，不要默认 Whisper**——Whisper 会把粤语转写成普通话，口语用字、语气词、地域表达会丢，信息量下降。

- **SenseVoiceSmall**（FunAudioLLM 开源）：234M 参数，支持 zh / en / ja / ko / **yue（粤语）**；**原生保留粤语口语用字**；CPU 友好、单次非自回归前向，本机可直接跑。
- **FunASR**（通义实验室）：Fun-ASR-Nano 800M，31 语种，自带 VAD + 标点 + 说话人管线，可起 OpenAI 兼容服务。
- 其他可选：Paraformer、faster-whisper（这两个本次未实测）。
- 本技能默认仍走第 6 步的 `analyze_audio`（免部署）；上面这套是**自建转写**的选型，当 `analyze_audio` 结果不理想、或必须保证粤语保真时用它。

**原则**：**这不是终点，抓不到就往下走完**——页面抓不到口播 ≠ 解析结束。三级兜底之后还有第四级（下载 → 抽音 → 转写），走完再给用户结论。

---

## 第三部分：微信公众号生态解析

### 1. 微信公众号链接识别

**链接特征**：
- `https://mp.weixin.qq.com/s/xxx`（永久链接，最常见）
- `https://mp.weixin.qq.com/s?__biz=xxx&mid=xxx&idx=xxx&sn=xxx`（临时链接）
- 微信文章分享口令（"复制打开微信"）

**为什么直接抓取会失败**：
- 微信公众号的robots.txt禁止了自动抓取
- PC端User-Agent会被拦截，必须用移动端UA
- 部分文章需要微信登录态才能看

### 2. 微信公众号文章解析方法（按优先级兜底）

**方法1：移动端UA直接抓取（首选，成功率80%）**

微信公众号对移动端UA比较宽松，用iPhone Safari的UA可以绕过大部分反爬：

```python
import requests
from bs4 import BeautifulSoup

headers = {
    'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9',
}

response = requests.get(url, headers=headers, timeout=10)
soup = BeautifulSoup(response.text, 'html.parser')

# 提取标题
title = soup.find('h1', id='activity-name') or soup.find('meta', property='og:title')
# 提取作者
author = soup.find('a', id='js_name') or soup.find('meta', attrs={'name': 'author'})
# 提取正文（核心容器）
content = soup.find('div', id='js_content') or soup.find('div', class_='rich_media_content')
# 提取发布时间
publish_time = soup.find('em', id='publish_time') or soup.find('meta', property='article:published_time')
```

**正文提取要点**：
- 正文在`#js_content`或`.rich_media_content`容器里
- 图片用`data-src`属性（不是`src`），这是微信的懒加载机制
- 无水印原图：把图片URL里的`wx_fmt=png`等参数保留，去掉`wx_lazy=1`
- 视频在`iframe`或`mpvoice`标签里

**方法2：Jina Reader兜底（成功率90%）**

如果移动端UA也被拦截，用Jina的网页阅读服务：
```
https://r.jina.ai/https://mp.weixin.qq.com/s/xxx
```
Jina会用真实浏览器渲染页面，返回干净的Markdown文本。不需要API key，直接在URL前面加`https://r.jina.ai/`即可。

**方法3：第三方API兜底**

- TikHub API：`https://api.tikhub.io/api/v1/wechat_mp/v2/fetch_article_detail_h5`（需要token）
- UniFuncs网页阅读API：`https://api.unifuncs.com/api/web-reader/{url}?apiKey=xxx`
- 天聚数行微信文章API（部分已下线）

**方法4：浏览器自动化（最后兜底）**

以上都失败时，用Playwright/Puppeteer启动真实浏览器渲染页面：
```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)')
    page.goto(url, wait_until='networkidle')
    title = page.title()
    content = page.locator('#js_content').inner_text()
    browser.close()
```

**方法5：用户手动复制（最终兜底）**

所有自动化方法都失败时，告诉用户："这篇文章需要登录才能看，你可以把文章内容复制给我，我来分析。"

### 3. 解析输出格式

```
【微信公众号文章解析结果】
公众号：XXX
作者：XXX
标题：XXX
发布时间：XXX
原文链接：XXX
---
内容摘要：XXX（2-3句话概括）
---
正文：
（完整正文内容）
---
附件：
- 文章图片：XXX（无水印原图列表）
- 文章视频：XXX（如果有）
```

### 4. 微信公众号解析的特殊技巧

- **图片无水印**：微信文章里的图片本身就是无水印的，直接提取`data-src`即可，不需要额外去水印
- **音频提取**：文章里的语音在`<mpvoice>`标签里，`voice_encode_fileid`属性是音频ID
- **视频提取**：文章里的视频在`<iframe>`里，src是腾讯视频的播放页
- **阅读量/在看数**：这些数据需要登录态才能获取，普通抓取拿不到
- **临时链接失效**：`__biz=xxx&mid=xxx`格式的临时链接会过期，永久链接`/s/xxx`不会失效

---

## 自动识别触发（不用用户说"解析"）

用户发任何包含以下内容的消息，自动触发解析：

| 触发条件 | 例子 | 自动做什么 |
|---------|------|-----------|
| 包含"复制打开豆包" | "复制打开豆包，看看【XXX】..." | 自动提取链接，解析豆包内容 |
| 包含"复制打开抖音" | "复制打开抖音，看看【XXX的作品】..." | 自动提取链接，解析抖音内容 |
| 包含`doubao.com`链接 | "https://www.doubao.com/video-sharing?..." | 自动判断类型，解析豆包内容 |
| 包含`douyin.com`/`v.douyin.com`链接 | "https://v.douyin.com/xxx/" | 自动短链重定向，解析抖音内容 |
| 包含`iesdouyin.com`链接 | "https://www.iesdouyin.com/share/video/..." | 直接解析抖音内容 |
| 包含`mp.weixin.qq.com`链接 | "https://mp.weixin.qq.com/s/xxx" | 自动用移动端UA解析微信公众号文章 |
| 用户说"这个链接" | "你看看这个链接里有什么" | 自动判断平台，解析内容 |

**核心原则**：不要等用户说"帮我解析一下"才动——看到豆包或抖音链接/口令，自动解析，解析完直接给用户看内容。

---

## 解析输出格式

解析完成后，按以下格式输出：

```
【解析结果】
平台：豆包/抖音
类型：视频/图文作品/对话/图片/智能体/直播
标题：XXX
作者：XXX
发布时间：XXX
内容摘要：XXX（2-3句话概括）
---
详细内容：
（完整的正文/对话/视频描述/图文文字）
---
附件：
- 视频下载地址：XXX（如果有）
- 图片原图：XXX（如果有）
- 无水印下载：XXX（如果有）
```

**抖音解析的特殊说明**：
- 如果是视频作品，web.fetch只能抓到标题和描述，抓不到视频画面里的文字——在输出里注明"视频画面内容需要下载视频后提取字幕"
- 如果是图文作品，描述里通常包含完整文字内容——直接输出完整文字
- 如果抓不到完整内容，用general_search补充后再输出

---

## 反向边界

- 我解析豆包和抖音两大生态的内容——其他平台（快手/B站/YouTube等）用doubao-video-extract或对应的解析技能
- 我不破解需要登录才能看的私密内容——如果链接需要登录，告诉用户"这个内容需要登录才能看"
- 我不下载受版权保护的内容用于商用——只做内容提取和分析
- 我不修改原始内容——只提取，不改写（改写交给写作助手）
- 抖音视频画面里的文字内容，我不直接识别——需要下载视频后用doubao-video-extract做字幕提取
- 抖音评论区内容，我不抓取——动态渲染抓不到，需要用户截图或复制

---

## 和其他技能的联动

| 场景 | 联动谁 | 怎么联动 |
|------|--------|---------|
| 解析完视频要剪辑 | 音视频处理 | 内容生态解析(下载视频) → 音视频处理(剪辑/加字幕) |
| 解析完视频要提取字幕 | doubao-video-extract | 内容生态解析(下载视频) → doubao-video-extract(提取字幕/逐字稿) |
| 第四级兜底转写完成 | 音视频处理 / 写作助手 | 下载 → 抽音 → 转写拿到逐字稿 → 音视频处理(剪辑/加字幕) / 写作助手(总结/改写/去AI腔) |
| 解析完内容要总结/改写 | 写作助手 | 内容生态解析(提取内容) → 写作助手(总结/改写) |
| 解析完图片要做设计 | 设计创作 | 内容生态解析(提取原图) → 设计创作(做海报/配图) |
| 解析完要做数据 | 表格数据 | 内容生态解析(提取结构化数据) → 表格数据(分析/建模) |
| 解析失败兜底 | 网页采集 | 内容生态解析失败 → 网页采集(直接抓页面) |
| 抖音抓不到正文 | general_search | 内容生态解析(只抓到标题) → general_search(搜标题+作者补充完整内容) |
| 解析完自动路由 | 全能助手 | 内容生态解析(提取内容) → 全能助手(自动判断内容类型，路由到对应skill) |

---

## 常见问题处理

| 问题 | 怎么处理 |
|------|---------|
| 链接已失效/删除 | 告诉用户"这个链接已失效，内容可能已被删除" |
| 需要登录才能看 | 告诉用户"这个内容需要登录才能看，你可以登录后再分享，或者把内容复制给我" |
| 抖音只抓到标题，抓不到正文 | 用general_search搜标题+作者名，补充完整内容；如果是视频作品，告诉用户"视频画面内容需要下载后提取字幕" |
| 解析出来内容不全 | 换一种解析方式（web.fetch → 第三方API → general_search补充 → 让用户复制内容） |
| 视频下载失败 | 换第三方解析API，或者降画质/换格式 |
| 口令里提取不到链接 | 让用户重新发一次，或者直接发链接不要发口令 |
| 抖音短链重定向失败 | 直接用web.fetch抓短链页面，或者让用户发完整链接 |
| 图文作品图片提取失败 | 用第三方无水印API，或者让用户截图 |
| 微信公众号文章抓取失败 | 按优先级兜底：①移动端UA重抓 ②Jina Reader（r.jina.ai/URL） ③第三方API ④Playwright浏览器自动化 ⑤让用户复制内容 |
| 微信公众号文章需要登录 | 告诉用户"这篇文章需要登录才能看，你可以把内容复制给我" |

---

## 解析后自动路由（核心联动）

解析完内容后，**不要停下来**——自动判断内容类型，路由到对应的skill继续处理：
> 汲取/借鉴类内容（用户指"参考/借鉴/学习/更新"外部对象）解析后 → 落库前强制过深层借鉴五层（表层→结构→机制→失效边界→自检，见 全能助手 references/shared/deep-drawing.md）。

| 解析出的内容类型 | 自动路由到 | 做什么 |
|----------------|-----------|--------|
| 视频（需要剪辑/加字幕） | 音视频处理 | 下载视频→剪辑→加字幕→调色 |
| 视频（需要提取字幕/逐字稿） | doubao-video-extract | 下载视频→提取字幕→生成逐字稿→总结 |
| 文章/图文/对话（需要总结/改写） | 写作助手 | 提取内容→总结→改写→去AI腔 |
| 图片（需要做设计/配图） | 设计创作 | 提取原图→做海报→配图→审美驱动交互 |
| 数据/榜单（需要分析） | 表格数据 | 提取结构化数据→分析→建模→可视化 |
| 项目/工具（需要评估整合） | 智能体开发/写代码 | 提取项目信息→评估→整合到skill体系 |
| 情感/关系内容 | 恋爱婚姻 | 提取内容→情感分析→给出建议 |
| 健康/医学内容 | 健康医疗 | 提取内容→循证评估→给出建议 |
| 金融/股票内容 | 股票投资 | 提取内容→财务分析→给出建议 |
| 自我成长话术（"X研究团队揭露Y导致Z"类/穷人习惯/富人思维类） | 第一性原理 | 例8拆穿：伪造背书（同条习惯跨版本大学名不一致）→因果倒置（贫困占用认知带宽，习惯差是结果非原因）→重构为认知带宽自查表，防受害者指责（联动 写作助手·标题党反面教材、健康减脂管家·认知带宽自查表） |
| 对仗鸡汤（"X大陷阱/隐形坑/认知觉醒"类，无出处无数据） | 第一性原理 | 例9拆穿：同源搬运核验（第几遍被搬）→错配机制（不投入X却索要Y）→只取"投入-结果对账"动作；防受害者指责/物质决定论（联动 写作助手·对仗鸡汤反面教材、健康减脂管家·错配自查） |
> 路由权威：本表的路由目标判定以 全能助手 references/shared/router-table.md 为唯一权威；与该表冲突时，以 router-table.md 为准。

**核心原则**：解析是起点，不是终点——用户发一个链接，一条龙走完（解析→分析→产出），不用用户一步步指挥。

---

## Agent Reach 速查入口（互联网能力 · 精简版）

> 安装 / 体检 / 完整命令 / 逐渠道缺口表，见「网页采集」技能的「Agent Reach」一节——**权威副本只此一份，勿复制**；本节只做指路 + 速查。

### 触发条件
- 用户问"某个平台 / 网站现在能不能看""这个渠道怎么装、怎么才通"
- 要给 Agent 加或查互联网能力（B站 / RSS / 全网语义搜索 …）
- 要体检某个渠道：到底是"没装"、还是"网络不通"、还是"缺凭据"

### 能力速查表（平台 → 上游工具 → 命令）

| 平台 / 能力 | 上游工具（绝对路径） | 命令样例 | 本机状态 |
|---|---|---|---|
| **主入口·体检** | `%USERPROFILE%\.agent-reach-venv\Scripts\agent-reach.exe` | `$AR doctor` / `$AR doctor --json` / `$AR watch` | v1.5.0，可跑 |
| **B站** | `%USERPROFILE%\.agent-reach-venv\Scripts\bili.exe` | `bili search "开源大模型" --type video -n 5` | ✅ 可用 |
| **RSS** | venv 内的 feedparser | `feedparser.parse(<源URL>)` | ✅ 可用 |
| **全网语义搜索** | `%USERPROFILE%\nodejs\mcporter.cmd` | `mcporter call exa.web_search_exa query="…"` | ✅ 可用 |
| GitHub | `%USERPROFILE%\.local\bin\gh.exe` | `gh repo view <owner/repo>` | ❌ 缺 PAT |
| YouTube | `%USERPROFILE%\.agent-reach-venv\Scripts\yt-dlp.exe` | `yt-dlp --dump-json <url>` | ❌ 网络不通 |
| 任意网页 | Jina Reader | `curl.exe https://r.jina.ai/<url>` | ❌ 不可达 |

`$AR = '%USERPROFILE%\.agent-reach-venv\Scripts\agent-reach.exe'`

> ⚠️ doctor 会**假阳性**（`任意网页 ✅`、`YouTube ✅` 实测都不通）也会**假阴性**（`全网语义搜索 [!]` 实测可用）——任何渠道都要实调一次再下结论，方法见「网页采集」的权威副本。

### 安装位置
`%USERPROFILE%\.agent-reach-venv`（Python 3.13.13 / Agent Reach v1.5.0）。本机**没有系统级 PATH 入口**，一律用绝对路径调用。

---

## 质量保障闸门（解析交付前必过）

1. **防漏解析**——用户发的消息里有几个链接/口令？都提取了吗？不要只解析第一个就停
2. **防内容不全**——抖音只抓到标题？用general_search补充了吗？图文作品的描述文字提取完整了吗？
3. **防错误路由**——解析出的内容类型判断对吗？视频不要路由到写作助手，文章不要路由到音视频处理
4. **防死链**——链接已失效/需要登录的，明确告诉用户，不要假装解析成功
5. **防版权风险**——下载的视频/图片只做个人学习用，商用要提醒版权问题

**任何一项不通过→补充解析或明确告知用户，全部通过才能交付。**
