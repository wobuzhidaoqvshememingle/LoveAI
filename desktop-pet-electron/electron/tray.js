/**
 * tray.js
 * 系统托盘：
 *  - 托盘图标（优先读取 assets/tray-icon.png，没有则用代码生成的 16x16 粉色圆形占位图）
 *  - 右键菜单：显示/隐藏宠物、切换角色、设置、开机启动、退出
 *  - 左键单击托盘图标：切换宠物显示/隐藏
 *  - 「切换角色」「设置」通过 webContents.send('tray:command', cmd) 通知渲染进程
 */

const { app, Tray, Menu, nativeImage, ipcMain, dialog } = require('electron');
const path = require('path');
const settingsStore = require('./settings-store');
const autoLaunch = require('./auto-launch');

let tray = null;
let mainWindow = null;

/** 生成一个 32x32 的深青色圆形占位图标（BGRA 原始像素） */
function generatePlaceholderIcon() {
  const size = 32;
  const buf = Buffer.alloc(size * size * 4); // 每行 size 像素，每像素 4 字节 BGRA
  const cx = size / 2 - 0.5;
  const cy = size / 2 - 0.5;
  const r = size / 2 - 0.5;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - cx;
      const dy = y - cy;
      const idx = (y * size + x) * 4;
      if (dx * dx + dy * dy <= r * r) {
        buf[idx] = 0x6c;     // B
        buf[idx + 1] = 0x5a; // G
        buf[idx + 2] = 0x2d; // R（深青 #2d5a6c）
        buf[idx + 3] = 0xFF; // A
      }
    }
  }
  return nativeImage.createFromBitmap(buf, { width: size, height: size });
}

/** 加载托盘图标：优先角色头像，其次 assets/tray-icon.png，最后占位图 */
function loadIcon() {
  const fs = require('fs');
  // P1-10：优先用当前角色头像（cybergf/character.png），缩到 32x32 作为托盘图标
  const candidatePaths = [
    path.join(app.getAppPath(), 'assets', 'models', 'cybergf', 'character.png'),
    path.join(app.getAppPath(), 'assets', 'tray-icon.png'),
  ];
  for (const p of candidatePaths) {
    try {
      if (fs.existsSync(p)) {
        const img = nativeImage.createFromPath(p);
        if (!img.isEmpty()) {
          return img.resize({ width: 32, height: 32 });
        }
      }
    } catch (e) { /* 尝试下一个候选 */ }
  }
  return generatePlaceholderIcon();
}

/** 通知渲染进程一条托盘命令 */
function sendTrayCommand(cmd) {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('tray:command', cmd);
  }
}

/** 切换宠物窗口显示/隐藏 */
function toggleWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  if (mainWindow.isVisible()) {
    mainWindow.hide();
  } else {
    mainWindow.show();
    mainWindow.setSkipTaskbar(true); // 桌宠永远不进任务栏
  }
  refreshMenu();
}

/**
 * P0-5：共享菜单模板——托盘右键 和 渲染层右键角色弹菜单 都用它。
 * 菜单项：切换角色 / 设置 / 窗口置顶(checkable) / 隐藏宠物 / 开机启动 / 退出
 */
function buildPetMenu() {
  const visible = mainWindow && !mainWindow.isDestroyed() && mainWindow.isVisible();
  const autoOn = autoLaunch.isEnabled();
  const alwaysOnTop = mainWindow && !mainWindow.isDestroyed() ? mainWindow.isAlwaysOnTop() : true;

  return Menu.buildFromTemplate([
    { label: '切换角色', click: () => sendTrayCommand('next-character') },
    { label: '设置...', click: () => sendTrayCommand('toggle-settings') },
    {
      label: '窗口置顶',
      type: 'checkbox',
      checked: alwaysOnTop,
      click: (item) => {
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.setAlwaysOnTop(item.checked);
          settingsStore.set('window.alwaysOnTop', item.checked);
        }
      }
    },
    { type: 'separator' },
    {
      label: visible ? '隐藏宠物' : '显示宠物',
      click: () => toggleWindow()
    },
    { type: 'separator' },
    {
      label: '开机启动',
      type: 'checkbox',
      checked: autoOn,
      click: (item) => {
        // B-19：dev 模式下拦截，弹提示并 revert 勾选状态
        if (!app.isPackaged) {
          dialog.showMessageBox(mainWindow, {
            type: 'info',
            title: 'LoveAI 桌宠',
            message: '开发模式下不支持开机启动',
            detail: '当前运行的是 electron.exe 调试进程，注册开机项会启动一个空白窗口。打包后该选项会自动生效。',
            buttons: ['知道了']
          });
          item.checked = autoLaunch.isEnabled();
          return;
        }
        autoLaunch.setEnabled(item.checked);
        settingsStore.set('system.autoLaunch', item.checked);
      }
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
}

/** 根据当前状态重建托盘菜单 */
function refreshMenu() {
  if (!tray) return;
  tray.setContextMenu(buildPetMenu());
}

/** 初始化托盘 */
function init(window) {
  mainWindow = window;

  tray = new Tray(loadIcon());
  tray.setToolTip('LoveAI 桌宠');

  // 左键单击托盘图标：切换显示/隐藏
  tray.on('click', () => toggleWindow());

  refreshMenu();

  // 监听窗口显示/隐藏变化（例如渲染进程调用 hide），同步菜单文字
  if (mainWindow) {
    mainWindow.on('show', () => refreshMenu());
    mainWindow.on('hide', () => refreshMenu());
  }

  // 渲染进程请求刷新菜单（例如设置里改了开机启动）
  ipcMain.on('tray:refresh', () => refreshMenu());

  return tray;
}

module.exports = {
  init,
  refreshMenu,
  toggleWindow,
  buildPetMenu
};
