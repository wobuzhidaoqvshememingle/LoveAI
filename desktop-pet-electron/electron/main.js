/**
 * main.js — Electron 主进程入口
 * 职责：
 *  - 创建透明、无边框、置顶的桌宠窗口（300x420）
 *  - 初始化设置存储、IPC、系统托盘、开机启动
 *  - 加载渲染进程 renderer/index.html
 *  - Windows 下关闭所有窗口不退出（仅托盘退出才退出）
 */

const { app, BrowserWindow, screen, ipcMain, session } = require('electron');
const path = require('path');

// ============================================================
// L522 / M12 / REQ-713：dev/打包态 settings.json 统一
// ------------------------------------------------------------
// 背景：
//   - dev 态 `npm start` 走 `electron electron/main.js`（显式脚本路径），
//     Electron 不加载本目录 package.json，app.getName() 退回 "Electron"，
//     userData 落到 %APPDATA%\Electron\。
//   - 打包态用 productName=LoveAIPet，userData 落到 %APPDATA%\LoveAIPet\。
//   - 历史旧打包用 name=loveai-desktop-pet，userData 落到 %APPDATA%\loveai-desktop-pet\。
//   三处互不相通，dev 改的设置打包看不见（"设了没反应"根因）。
// 做法：在任何模块读 userData 之前，显式钉死到 %APPDATA%\loveai-desktop-pet
//   （README L102 文档路径 + 历史打包目录已存在 digital-human 缓存）。
//   dev / 打包此后读写同一份 settings.json。
// 必须在 require('./settings-store') 等模块之前调用；这些模块只在函数内读
// app.getPath('userData')，不在模块顶层读，故此处设置后即生效。
// ============================================================
app.setPath('userData', path.join(app.getPath('appData'), 'loveai-desktop-pet'));

const settingsStore = require('./settings-store');
const ipc = require('./ipc');
const tray = require('./tray');
const autoLaunch = require('./auto-launch');
const dhManager = require('./dh-manager');

// v3.2.0 (BUG-005 修复)：dev 模式下 app.getVersion() 会 fallback 到
// Electron 自身版本（30.5.1）而非 package.json 的 3.1.0。改为硬编码读
// package.json 的 version 字段。
function readPetVersion() {
  try {
    const pkgPath = path.join(__dirname, '..', 'package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
    return String(pkg.version || '0.0.0');
  } catch (e) {
    try { return app.getVersion(); } catch (_) { return '0.0.0'; }
  }
}

let mainWindow = null;

// B-34：每次会话首次放行麦克风权限时，给 renderer 发一次 toast 提示（不重复打扰）
let _micToastShown = false;

/** 创建主窗口 */
function createWindow() {
  const s = settingsStore.getAll();
  const { width, height } = s.window;

  // 计算初始位置：屏幕右下角（若上次保存过 x/y 则用上次的）
  let initX = s.window.x;
  let initY = s.window.y;
  if (initX == null || initY == null) {
    const display = screen.getPrimaryDisplay();
    const area = display.workAreaSize;
    initX = area.width - width - 80;   // P2-3：距右边 80px
    initY = area.height - height - 80; // P2-3：距底部 80px
  }

  // B-02：边界校正——上次位置可能落在已拔出的副屏外/工作区外，
  // 夹回某个显示器 workArea 内（至少露出 60px），避免下次启动"消失"。
  const displays = screen.getAllDisplays();
  let targetDisplay = null;
  for (const d of displays) {
    const wa = d.workArea;
    if (initX >= wa.x && initX <= wa.x + wa.width &&
        initY >= wa.y && initY <= wa.y + wa.height) {
      targetDisplay = d; break;
    }
  }
  if (!targetDisplay) targetDisplay = screen.getPrimaryDisplay();
  const wa = targetDisplay.workArea;
  const VIS = 60;
  initX = Math.max(wa.x, Math.min(initX, wa.x + wa.width - VIS));
  initY = Math.max(wa.y, Math.min(initY, wa.y + wa.height - VIS));

  mainWindow = new BrowserWindow({
    width,
    height,
    x: Math.round(initX),
    y: Math.round(initY),
    frame: false,            // 无边框
    transparent: true,       // 透明背景
    alwaysOnTop: s.window.alwaysOnTop !== false,
    resizable: false,        // 不可拉伸
    skipTaskbar: true,       // 不进任务栏
    hasShadow: false,         // 不要阴影（透明窗口阴影会变成黑块）
    backgroundColor: '#00000000', // Windows 透明窗口必须设置
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true, // 开启上下文隔离
      nodeIntegration: false,  // 关闭 node 集成
      sandbox: false            // preload 里用了 require，必须关 sandbox
    }
  });

  // P0-1：默认整个窗口鼠标穿透，渲染层 mousemove 命中角色时通过 IPC 切回可交互
  // forward:true 让穿透时 mousemove 仍能转发到 renderer（用于命中检测）
  mainWindow.setIgnoreMouseEvents(true, { forward: true });

  // P0-3/P1-6：不在窗口级 setOpacity（Windows transparent+setOpacity<1 会出黑边），
  // 改由 renderer CSS `#stage canvas { opacity: 0.95 }` 控制角色半透明。

  // 加载渲染进程页面（本地 file:// 协议）
  // main.js 在 electron/ 下，renderer/ 在项目根目录，所以从 __dirname 往上一级
  const rendererPath = path.join(__dirname, '..', 'renderer', 'index.html');
  mainWindow.loadFile(rendererPath);

  // 开发模式自动打开 DevTools
  if (process.argv.includes('--dev')) {
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

/** App 就绪后初始化全部模块 */
app.whenReady().then(() => {
  // 0. 放行麦克风权限（真语音输入 getUserMedia 必需）
  // B-34：首次放行时通过 mic-toast 事件通知 renderer 弹一次提示气泡
  session.defaultSession.setPermissionRequestHandler((_wc, permission, callback) => {
    if (permission === 'media' || permission === 'audioCapture') {
      callback(true);
      if (!_micToastShown) {
        _micToastShown = true;
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.webContents.send('mic-toast', { message: '🎤 正在使用麦克风录音' });
        }
      }
    } else {
      callback(false);
    }
  });
  session.defaultSession.setPermissionCheckHandler((_wc, permission) => {
    return permission === 'media' || permission === 'audioCapture';
  });

  // 1. 设置存储
  settingsStore.init();

  // 2. 窗口
  createWindow();

  // 3. IPC
  ipc.init(mainWindow);

  // 4. 托盘
  tray.init(mainWindow);

  // 4.5 实时数字人模块（默认 off=2D；local 才常驻驱动进程）
  //     启动时跑 GPU 检测；mode=local 时 spawn 驱动并托管
  dhManager.init(mainWindow);

  // P1-5：贴边停靠——1 秒轮询窗口位置，拖到左右边缘 20px 内自动吸附半隐藏。
  // TODO(hover 弹出)：停靠后鼠标移到露出的 40px 上时，临时 setBounds 弹出完整窗口，
  // 5s 无 hover 再收回。当前 v1 只做吸附，hover 弹出留待后续。
  let _dockedSide = null; // 'left' | 'right' | null
  let _lastSavedX = null, _lastSavedY = null;
  setInterval(() => {
    if (!mainWindow || mainWindow.isDestroyed() || app.isQuitting) return;
    const [x, y] = mainWindow.getPosition();
    const [w] = mainWindow.getSize();
    const cx = x + w / 2;
    const display = screen.getDisplayNearestPoint({ x: cx, y: y });
    const wa = display.workArea;

    if (_dockedSide === null) {
      if (x < wa.x + 20) {
        // 左边缘：吸附到只露 40px
        mainWindow.setPosition(wa.x - w + 40, y);
        _dockedSide = 'left';
        settingsStore.set('window.x', wa.x - w + 40);
        settingsStore.set('window.y', y);
        _lastSavedX = wa.x - w + 40; _lastSavedY = y;
      } else if (x + w > wa.x + wa.width - 20) {
        mainWindow.setPosition(wa.x + wa.width - 40, y);
        _dockedSide = 'right';
        settingsStore.set('window.x', wa.x + wa.width - 40);
        settingsStore.set('window.y', y);
        _lastSavedX = wa.x + wa.width - 40; _lastSavedY = y;
      } else {
        // 未停靠：5 秒内位置变化 >10px 则持久化（原生拖拽后位置保存）
        if (_lastSavedX === null || Math.abs(x - _lastSavedX) > 10 || Math.abs(y - _lastSavedY) > 10) {
          settingsStore.set('window.x', x);
          settingsStore.set('window.y', y);
          _lastSavedX = x; _lastSavedY = y;
        }
      }
    } else {
      // 已停靠：用户把窗口拖离边缘 30px 以上则解除停靠
      if (_dockedSide === 'left' && x > wa.x + 30) _dockedSide = null;
      else if (_dockedSide === 'right' && x + w < wa.x + wa.width - 30) _dockedSide = null;
    }
  }, 1000);

  // 5. 开机启动（同步设置里的开关到系统）
  autoLaunch.syncFromSettings(settingsStore.get('system.autoLaunch'));

  // 渲染进程同步查询版本号（v3.2.0：读 package.json 而非 app.getVersion()）
  ipcMain.on('app:getVersion', (event) => {
    event.returnValue = readPetVersion();
  });

  // macOS：激活时若没有窗口则重建
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

// Windows / Linux：关闭所有窗口时不退出（托盘常驻）
// 只有 macOS 默认在所有窗口关闭后退出
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    // 不调用 app.quit()，保持后台托盘运行
  }
});

// 退出前把开机启动状态写回设置，并杀掉数字人本地驱动进程（无孤儿进程）
app.on('before-quit', () => {
  app.isQuitting = true;
  try { dhManager.stopLocalDriver(); } catch (e) { /* noop */ }
});
app.on('will-quit', () => {
  try { dhManager.stopLocalDriver(); } catch (e) { /* noop */ }
});
