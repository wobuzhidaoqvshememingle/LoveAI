/**
 * auto-launch.js
 * 开机启动管理。
 * 不使用第三方 auto-launch 包，直接用 Electron 内置的 app.setLoginItemSettings。
 *  - Windows：写入注册表 Run 项
 *  - macOS：在系统设置-通用-登录项里出现
 */

const { app } = require('electron');

/** 当前是否开机启动 */
function isEnabled() {
  const settings = app.getLoginItemSettings();
  return !!settings.openAtLogin;
}

/**
 * 开启/关闭开机启动
 * @param {boolean} enable
 * @returns {boolean} 实际是否写入了系统（dev 模式返回 false）
 */
function setEnabled(enable) {
  // B-19：dev 模式下 process.execPath 是 electron.exe，
  // 注册成开机项会导致开机启动一个空白 electron，无任何意义。
  // 这里直接跳过注册表写入，由调用方（托盘/设置面板）提示用户。
  if (!app.isPackaged) {
    console.warn('[auto-launch] dev mode, skip auto-launch registration');
    return false;
  }
  const options = {
    openAtLogin: !!enable
  };
  app.setLoginItemSettings(options);
  console.log('[auto-launch] 开机启动 =', enable);
  return true;
}

/** 把设置里的 system.autoLaunch 同步到系统 */
function syncFromSettings(enabled) {
  // 只在状态不一致时写注册表，避免每次启动都写
  if (isEnabled() !== !!enabled) {
    setEnabled(!!enabled);
  }
}

module.exports = {
  isEnabled,
  setEnabled,
  syncFromSettings
};
