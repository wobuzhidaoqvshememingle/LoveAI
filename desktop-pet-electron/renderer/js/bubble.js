/**
 * bubble.js
 * 对话气泡：动态挂在角色头顶上方 8px，自动消失。
 * 新消息来时旧消息立即被替换。
 *
 * P1-3：位置不再硬编码 bottom:540px。构造时可选传入 getAnchorRect()：
 *   返回 { cx, top }（窗口内 CSS 坐标），show() 时把气泡定位到角色头顶；
 *   拿不到（模型未加载/异常）时 fallback 到窗口顶部 4px 居中。
 */

export class Bubble {
  /**
   * @param {HTMLElement} el  气泡根元素
   * @param {object} [opts]
   * @param {() => ({cx:number, top:number}) | null} [opts.getAnchorRect]  角色头顶锚点
   */
  constructor(el, opts = {}) {
    this.el = el;
    this.textEl = el.querySelector('.bubble-text');
    this._getAnchorRect = typeof opts.getAnchorRect === 'function' ? opts.getAnchorRect : null;
    this._hideTimer = null;
    this._defaultDuration = 3500;
  }

  /**
   * 显示文字
   * @param {string} text
   * @param {number} duration  毫秒，默认 3500
   */
  show(text, duration = this._defaultDuration) {
    if (this._hideTimer) {
      clearTimeout(this._hideTimer);
      this._hideTimer = null;
    }

    this.el.classList.remove('hidden', 'fading');
    // 触发重排，保证动画重新播放
    void this.el.offsetWidth;
    this.textEl.textContent = text;

    // P1-3：动态挂到角色头顶上方 8px；拿不到锚点 fallback 到顶部居中
    let anchor = null;
    if (this._getAnchorRect) {
      try { anchor = this._getAnchorRect(); } catch (e) { anchor = null; }
    }
    if (anchor && typeof anchor.cx === 'number' && typeof anchor.top === 'number') {
      this.el.style.left = anchor.cx + 'px';
      this.el.style.top = anchor.top + 'px';
      this.el.style.bottom = 'auto';
    } else {
      this.el.style.left = '50%';
      this.el.style.top = '4px';
      this.el.style.bottom = 'auto';
    }

    // 自动消失
    this._hideTimer = setTimeout(() => this.hide(), duration);
  }

  hide() {
    if (this._hideTimer) {
      clearTimeout(this._hideTimer);
      this._hideTimer = null;
    }
    this.el.classList.add('fading');
    setTimeout(() => {
      this.el.classList.add('hidden');
      this.el.classList.remove('fading');
    }, 300);
  }
}
