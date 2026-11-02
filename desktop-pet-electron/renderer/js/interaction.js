/**
 * interaction.js
 * 鼠标追踪（眼睛跟随）、窗口拖拽（IPC dragWindow）、点击/长按交互。
 * 不使用 CSS -webkit-app-region（会拦截透明区域、与点击穿透冲突），全部手动 JS 拖拽。
 *
 * 命中测试口径：model.view.getBounds()（PIXI 世界坐标 = 画布 CSS 像素坐标），外扩 10px padding。
 * 点击穿透（setClickThrough）由 app.js 统一管理，本文件只负责：
 *   - IPC 拖拽跟手（dragWindow 增量）
 *   - 命中角色时才更新眼睛跟随（P1-2）
 *   - tap 反应、onDragStart/onDragEnd 回调
 */

export class Interaction {
  /**
   * @param {object} opts
   * @param {HTMLElement} opts.canvasEl     PixiJS 渲染出来的 canvas
   * @param {CharacterModel} opts.model     角色模型（用于 setLookTarget / getBounds）
   * @param {StateMachine} opts.stateMachine
   * @param {EmotionSystem} opts.emotion
   * @param {Bubble} opts.bubble
   * @param {object} opts.characterConfig    当前角色配置（含 tapLines）
   * @param {(hit: boolean) => void} [opts.onTap]
   * @param {() => void} [opts.onDragStart] 拖拽开始（mousedown 命中角色）
   * @param {() => void} [opts.onDragEnd]   拖拽结束（位移>=5px）：上行坐标 + 贴边停靠
   */
  constructor({ canvasEl, model, stateMachine, emotion, bubble, characterConfig, onTap = () => {}, onDragStart = () => {}, onDragEnd = () => {} }) {
    this.canvas = canvasEl;
    this.model = model;
    this.stateMachine = stateMachine;
    this.emotion = emotion;
    this.bubble = bubble;
    this.charCfg = characterConfig;
    this.onTap = onTap;
    this.onDragStart = onDragStart;
    this.onDragEnd = onDragEnd;

    this._isDragging = false;
    this._dragStartX = 0;
    this._dragStartY = 0;
    this._dragTotalDx = 0;
    this._dragTotalDy = 0;
    this._winW = window.innerWidth;
    this._winH = window.innerHeight;

    this._bindEvents();
  }

  _bindEvents() {
    // 眼睛跟随（P1-2：内部会判断是否在角色命中区/拖拽中）
    window.addEventListener('mousemove', (e) => this._onMouseMove(e));

    // 鼠标按下：可能是拖拽（只在 canvas 上，即窗口可交互状态）
    this.canvas.addEventListener('mousedown', (e) => this._onMouseDown(e));
    window.addEventListener('mousemove', (e) => this._onDragMove(e));
    window.addEventListener('mouseup', (e) => this._onMouseUp(e));
  }

  /** P1-2/P0-6：光标(clientX/clientY)是否落在角色可见包围盒内（外扩 10px padding） */
  _isPointerOnModel(cx, cy) {
    if (!this.model || !this.model.view) return false;
    try {
      const b = this.model.view.getBounds();
      const pad = 10;
      return cx >= b.x - pad && cx <= b.x + b.width + pad &&
             cy >= b.y - pad && cy <= b.y + b.height + pad;
    } catch (e) { return false; }
  }

  _onMouseMove(e) {
    // P1-2：只在光标落在角色上（或正在拖拽）时才转视线，
    // 鼠标在透明区域/窗口外不再驱动眼睛
    if (!this._isDragging && !this._isPointerOnModel(e.clientX, e.clientY)) return;
    const x = (e.clientX / this._winW) * 2 - 1;
    const y = (e.clientY / this._winH) * 2 - 1;
    this.model.setLookTarget(x, y);
  }

  _onMouseDown(e) {
    if (e.button !== 0) return; // 只响应左键
    this._isDragging = true;
    this._dragStartX = e.clientX;
    this._dragStartY = e.clientY;
    this._dragTotalDx = 0;
    this._dragTotalDy = 0;
    this.stateMachine.setState('DRAGGING');
    try { this.onDragStart(); } catch (e) { /* 拖拽锁失败不影响拖动 */ }
    e.preventDefault();
  }

  _onDragMove(e) {
    if (!this._isDragging) return;
    const dx = e.clientX - this._dragStartX;
    const dy = e.clientY - this._dragStartY;
    this._dragTotalDx += dx;
    this._dragTotalDy += dy;

    // P1-1：增量 IPC 拖拽窗口（跟手）
    if (window.petAPI && typeof window.petAPI.dragWindow === 'function') {
      window.petAPI.dragWindow(dx, dy);
    }

    // 重置起点，下一次 mousemove 仍是增量
    this._dragStartX = e.clientX;
    this._dragStartY = e.clientY;
  }

  _onMouseUp(e) {
    if (!this._isDragging) return;
    this._isDragging = false;

    const moved = Math.abs(this._dragTotalDx) + Math.abs(this._dragTotalDy);
    this.stateMachine.setState('IDLE');

    // 位移 >= 5px 视为真实拖动结束
    if (moved >= 5) {
      try { this.onDragEnd(); } catch (e) { /* 上行失败不影响拖动 */ }
      return;
    }

    // 位移 < 5px 视为点击
    this._handleTap(e);
  }

  _handleTap(/* e */) {
    // 随机动作
    const motions = ['HAPPY', 'SURPRISED', 'IDLE'];
    const next = motions[Math.floor(Math.random() * motions.length)];
    this.stateMachine.setState(next);
    this.model.setExpression(next.toLowerCase());

    // 情绪 +1
    this.emotion.onTap();

    // 随机台词
    const lines = (this.charCfg && this.charCfg.tapLines) || ['嗯？'];
    const line = lines[Math.floor(Math.random() * lines.length)];
    this.bubble.show(line);

    this.onTap(true);
  }

  /** 窗口尺寸变化时调用 */
  resize() {
    this._winW = window.innerWidth;
    this._winH = window.innerHeight;
  }
}
