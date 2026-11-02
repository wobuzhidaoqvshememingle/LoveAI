/**
 * ipc.js
 * 主进程与渲染进程之间的 IPC 桥接：
 *  - 设置读写：settings:get / settings:set
 *  - 窗口拖拽：window:drag（渲染进程按住角色后持续发送相对位移 dx,dy）
 *  - 窗口控制：window:setPosition / window:setAlwaysOnTop / window:setOpacity
 *  - 设置变化广播：settings:changed（主进程 → 渲染进程）
 */

const { ipcMain, screen, app, Menu } = require('electron');
const settingsStore = require('./settings-store');
const dhManager = require('./dh-manager');
const tray = require('./tray');

let mainWindow = null;

/**
 * B-18：settings:set 可写 key 白名单。
 * 渲染端只能写这里列出的点路径（或向后兼容的顶层旧键），其余一律拒绝。
 */
const WRITABLE_SETTING_KEYS = new Set([
  // 嵌套真键（与 settings-store.js DEFAULT_SETTINGS 对齐）
  'pet.scale', 'pet.volume', 'pet.currentModel', 'pet.clickReaction',
  'window.alwaysOnTop', 'window.opacity',
  'window.x', 'window.y', 'window.width', 'window.height',
  'system.autoLaunch', 'system.startMinimized',
  'ws.url', 'ws.enabled', 'ws.reconnectInterval',
  'behavior.affection', 'behavior.mood', 'behavior.satiety',
  // 顶层旧键（settings-panel / 历史调用向后兼容）
  'petScale', 'volume', 'alwaysOnTop', 'autoLaunch', 'currentCharacter',
]);

/**
 * B-02：把窗口左上角坐标夹回所有显示器 workArea 的可见范围。
 * 至少保留 60px 露在屏内，避免拖到副屏外/拔线后下次启动"消失"。
 */
function clampPositionToVisible(x, y) {
  const displays = screen.getAllDisplays();
  if (!displays || displays.length === 0) return [Math.round(x), Math.round(y)];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const d of displays) {
    const wa = d.workArea;
    if (!wa) continue;
    if (wa.x < minX) minX = wa.x;
    if (wa.y < minY) minY = wa.y;
    if (wa.x + wa.width > maxX) maxX = wa.x + wa.width;
    if (wa.y + wa.height > maxY) maxY = wa.y + wa.height;
  }
  const VIS = 60; // 至少露出 60px
  const cx = Math.max(minX, Math.min(x, maxX - VIS));
  const cy = Math.max(minY, Math.min(y, maxY - VIS));
  return [Math.round(cx), Math.round(cy)];
}

/** 把当前设置推给渲染进程 */
function broadcastSettings() {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('settings:changed', settingsStore.getAll());
  }
}

/** 初始化所有 IPC 处理器 */
function init(window) {
  mainWindow = window;

  // ---------- 设置 ----------
  ipcMain.handle('settings:get', () => {
    return settingsStore.getAll();
  });

  ipcMain.handle('settings:set', (_event, key, value) => {
    // B-18：白名单校验，不在列表里的 key 拒绝写盘
    if (typeof key !== 'string' || !WRITABLE_SETTING_KEYS.has(key)) {
      console.warn('[ipc] settings:set 拒绝未授权 key:', key);
      return settingsStore.getAll();
    }
    settingsStore.set(key, value);
    return settingsStore.getAll();
  });

  // 设置变化时（包括托盘/开机启动等其它途径改的）广播给渲染进程
  settingsStore.onChange(() => {
    broadcastSettings();
  });

  // ---------- 窗口拖拽 ----------
  // 渲染进程按住角色后，按帧发送相对位移 {dx, dy}
  // B-01：拖动中只更新内存位置，不每帧写盘；防抖 500ms 后一次性 persist。
  // B-02：setPosition 前把坐标夹回所有显示器 workArea 可见范围。
  let dragPersistTimer = null;
  ipcMain.on('window:drag', (_event, dx, dy) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    const [x, y] = mainWindow.getPosition();
    let nextX = x + (dx || 0);
    let nextY = y + (dy || 0);
    [nextX, nextY] = clampPositionToVisible(nextX, nextY);
    mainWindow.setPosition(nextX, nextY);
    if (dragPersistTimer) clearTimeout(dragPersistTimer);
    dragPersistTimer = setTimeout(() => {
      dragPersistTimer = null;
      settingsStore.set('window.x', nextX);
      settingsStore.set('window.y', nextY);
    }, 500);
  });

  // ---------- 窗口位置 ----------
  ipcMain.on('window:setPosition', (_event, x, y) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    const [cx, cy] = clampPositionToVisible(Number(x) || 0, Number(y) || 0);
    mainWindow.setPosition(cx, cy);
  });

  // R3.3-76：取当前窗口左上角屏幕坐标（拖动结束后上行共享配置用）
  ipcMain.handle('window:getPosition', () => {
    if (!mainWindow || mainWindow.isDestroyed()) return [0, 0];
    return mainWindow.getPosition();
  });

  // ---------- 置顶 ----------
  ipcMain.on('window:setAlwaysOnTop', (_event, on) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    mainWindow.setAlwaysOnTop(!!on);
    settingsStore.set('window.alwaysOnTop', !!on);
  });

  // ---------- 透明度 ----------
  ipcMain.on('window:setOpacity', (_event, opacity) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    let op = Number(opacity);
    if (Number.isNaN(op)) op = 1.0;
    op = Math.min(1.0, Math.max(0.1, op));
    mainWindow.setOpacity(op);
    settingsStore.set('window.opacity', op);
  });

  // ---------- 鼠标穿透开关（P0-1） ----------
  // renderer 监听 mousemove，命中角色时调 setClickThrough(false)，空白处调 true
  ipcMain.on('window:setClickThrough', (_event, enabled) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    mainWindow.setIgnoreMouseEvents(!!enabled, { forward: true });
  });

  // ---------- 右键菜单（P0-5） ----------
  // renderer canvas contextmenu → 在指定屏幕坐标弹出桌宠右键菜单
  ipcMain.on('window:showContextMenu', (_event, x, y) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    try {
      const alwaysOnTop = !!settingsStore.get('window.alwaysOnTop');
      const menu = Menu.buildFromTemplate([
        {
          label: '切换角色',
          click: () => {
            if (!mainWindow || mainWindow.isDestroyed()) return;
            mainWindow.webContents.send('tray:command', 'next-character');
          }
        },
        {
          label: alwaysOnTop ? '取消置顶' : '窗口置顶',
          type: 'checkbox',
          checked: alwaysOnTop,
          click: () => {
            if (!mainWindow || mainWindow.isDestroyed()) return;
            const next = !settingsStore.get('window.alwaysOnTop');
            mainWindow.setAlwaysOnTop(!!next);
            settingsStore.set('window.alwaysOnTop', !!next);
          }
        },
        {
          label: '隐藏宠物',
          click: () => tray.toggleWindow()
        },
        { type: 'separator' },
        {
          label: '退出',
          click: () => {
            app.isQuitting = true;
            app.quit();
          }
        }
      ]);
      menu.popup({ window: mainWindow, x: Math.round(Number(x)) || 0, y: Math.round(Number(y)) || 0 });
    } catch (e) {
      console.warn('[ipc] showContextMenu 失败:', e);
    }
  });

  console.log('[ipc] 所有 IPC 处理器已注册');

  // ---------- 实时数字人（可勾选模块，默认 off=2D） ----------
  // 读 digital-human/config.json
  ipcMain.handle('dh:getConfig', () => dhManager.readConfig());

  // 写模式（mode: off|local|cloud）。契约要求：必须重启生效。
  ipcMain.handle('dh:setConfig', (_event, patch) => {
    const next = dhManager.writeConfig(patch || {});
    return { config: next, restartRequired: true };
  });

  // 取启动时的 GPU 检测结果
  ipcMain.handle('dh:getGPU', () => dhManager.getGpuInfo());

  // cloud 模式说话：主进程 spawn client.py，读末行 JSON；失败 fail-closed
  ipcMain.handle('dh:cloudGenerate', async (_event, audioUrl) => {
    try {
      return await dhManager.cloudGenerate(audioUrl);
    } catch (e) {
      return { ok: false, reason: e.message };
    }
  });

  console.log('[ipc] 数字人 IPC 已注册');

  // ---------- 应用重启（B-16：数字人模式切换后由渲染端 confirm 触发） ----------
  ipcMain.handle('app:relaunch', () => {
    console.log('[ipc] 收到重启请求，relaunch + exit');
    app.relaunch();
    app.exit(0);
  });
}

module.exports = {
  init,
  broadcastSettings
};
