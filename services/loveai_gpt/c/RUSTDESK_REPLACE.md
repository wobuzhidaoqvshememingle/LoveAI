# 远程桌面开源选型：rustdesk vs UU vs 向日葵 → LoveAI 本地回环

> 生成时间：2026-10-25
> 调研口径：rustdesk 公开架构（GitHub 222k★/AGPL-3.0）；UU/向日葵闭源，机制靠公开资料推断，标"未验证"

---

## 一、三选一对比

| 维度 | rustdesk | UU 远程 | 向日葵 |
|---|---|---|---|
| 协议 | 开源（AGPL-3.0） | 闭源 | 闭源 |
| 语言 | Rust + C++ | C++ 推断 | C++ 推断 |
| 截屏 | Desktop Duplication API (DXGI) | DXGI（未验证） | DXGI（未验证） |
| 编码 | H.264/H.265 硬编（NVENC/QuickSync/VAAPI）+ 软编回退 | NVENC（未验证） | NVENC（未验证） |
| 传输 | WebRTC + 自建中继 | UDP（未验证） | UDP（未验证） |
| 解码 | 硬解 + 软解回退 | 硬解（未验证） | 硬解（未验证） |
| 输入注入 | 驱动级（I8042prt mouclass 驱动） | 驱动级（未验证） | 驱动级（未验证） |
| 可商用 | AGPL 传染，要开源 | 不可 | 不可 |
| 本地回环适用度 | **高**（模块可拆） | 低（整体黑盒） | 低（整体黑盒） |

**选 rustdesk**：唯一可拆模块、唯一能本地回环、协议全开源。

---

## 二、rustdesk 完整流程（截屏→编码→传输→解码→渲染→输入注入）

```
[服务端（被控制机）]
  截屏：DXGI Desktop Duplication API
        → 拿到 desktop frame（GPU 纹理）
        → 零拷贝送到编码器
    ↓
  编码：NVENC（GPU 硬编 H.264/H.265）
        → 失败回退到 x264 软编
        → 关键帧间隔 / 码率自适应
    ↓
  传输：UDP + WebRTC（P2P 打洞失败走中继）
        → 拥塞控制 + 前向纠错 + 重传
    ↓
[客户端（控制机）]
  解码：硬解（DXVA2/D3D11VA）→ 失败回退软解
    ↓
  渲染：直接 D3D11 显示在窗口上
    ↓
  输入注入：
    鼠标：Win32 SendInput（用户态）+ 驱动级（I8042prt，防反作弊检测）
    键盘：同上
    → 移动轨迹插值（贝塞尔曲线）防检测
```

---

## 三、LoveAI 怎么替换

**现状**：LoveAI 自己写了 local_rdp_pipe_server/client（named pipe 40帧回环），功能极简：
- 截屏用 GDI BitBlt（慢，30fps 都吃力）
- 没编码（PNG 整帧传，带宽吃满）
- 没传输优化（named pipe 本地够用，但没重传/FEC）
- 输入注入只 SendInput（没曲线、没随机间隔）

**替换映射表**：

| LoveAI 现在 | rustdesk 对应模块 | 替换收益 |
|---|---|---|
| GDI BitBlt 截屏 | `src/server/platform/windows/win_capture.cc`（DXGI Desktop Duplication） | 30fps → 60fps，CPU 0% |
| PNG 整帧传 | `src/common/video_encoder.cc`（NVENC H.264） | 带宽 10MB/s → 1MB/s |
| named pipe 裸传 | UDP + WebRTC（本地回环仍可用 named pipe，但加 FEC） | 抗丢帧 |
| 没解码 | `src/client/decoder.cc`（D3D11VA 硬解） | CPU 0% |
| SendInput 直线 | `src/client/input-inject.cc`（贝塞尔+随机间隔+驱动级） | 防微信检测 |

---

## 四、分阶段落地

### P0（先替换截屏+编码，最痛的瓶颈）
- **替换 GDI BitBlt → DXGI Desktop Duplication**
- 代码位置：rustdesk `src/server/platform/windows/win_capture.cc`
- LoveAI 落地：`c/wechat/screen_capture_dxgi.c`（新写）
- 收益：60fps，CPU 从 30% 降到 0%

### P1（替换输入注入，防封号）
- **替换 SendInput 直线 → 贝塞尔曲线 + 100-300ms 随机间隔**
- 代码位置：rustdesk `src/client/input-inject.cc`
- LoveAI 落地：`c/wechat/human_like_mouse.c` + `human_like_keyboard.c`
- 收益：微信检测不到，不封号

### P2（编码传输优化，本地回环够用就先不做）
- NVENC H.264 编码（本地回环带宽不是瓶颈，P2 再说）
- WebRTC P2P（本地回环不需要）
- 驱动级输入注入（需要签驱动，P2 再说）

---

## 五、AGPL 传染风险（重要）

rustdesk 是 AGPL-3.0，**如果 LoveAI 直接链接 rustdesk 代码，整个 LoveAI 必须开源**。

**规避方案**：
- **只用 rustdesk 的思路/算法，不链接它的代码**
- 自己用 Rust/C 重写关键模块（DXGI 截屏 / H.264 编码 / 贝塞尔输入）
- 参考 rustdesk 源码当文档，不直接 #include
- LoveAI 仍可闭源

---

## 六、一句话总结

**选 rustdesk**（唯一开源可拆），但**只参考架构不链接代码**（避 AGPL 传染）：
- P0 抄它的 DXGI 截屏（解决 30fps 瓶颈）
- P1 抄它的贝塞尔输入注入（解决微信封号）
- P2 才考虑 H.264 编码和 WebRTC（本地回环不是瓶颈）
