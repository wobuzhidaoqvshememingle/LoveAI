/**
 * pet-frames.js  (R3.3-82 + idleLoop 升级 2026-10-31)
 * 连续帧动画控制器：
 *
 * 模式A（idleLoop 逐帧循环，新）：manifest 声明 idleLoop 数组时，
 *   idle 按帧顺序循环播放（默认 12fps），像动画片一样连贯动。
 *   说话/眨眼/表情仍然可以覆盖在 idleLoop 之上。
 *
 * 模式B（关键帧+淡入混合，旧）：无 idleLoop 时走 base↔breath_up 正弦混合 + 嘴型/眨眼序列。
 */

const DEFAULT_MANIFEST = {
  mouthSequence: ['base', 'mouth_01', 'mouth_02', 'mouth_03', 'mouth_04', 'mouth_03', 'mouth_02', 'mouth_05'],
  blinkSequence: ['base', 'eye_half', 'eye_closed', 'eye_half', 'base'],
  expressions: {
    idle: 'base', happy: 'expr_happy', surprised: 'expr_surprised',
    thinking: 'expr_thinking', sleeping: 'expr_sleeping',
    shy: 'expr_shy', angry: 'expr_angry', sad: 'expr_surprised',
  },
  idleLoop: null,        // 例: ['idle_000','idle_001',...,'idle_060']
  idleLoopFps: 12,       // idleLoop 播放帧率
};

const BLINK_STEP_S = 0.035;
const FADE_S = 0.09;
const BREATH_PERIOD_S = 3.2;
const BREATH_BLEND_MAX = 0.28;

export class PetFrameAnimator {
  /** @param {string} framesDir 形如 '../assets/models/cybergf/frames/' */
  constructor(framesDir) {
    this.framesDir = framesDir;
    this.manifest = DEFAULT_MANIFEST;
    this.images = {};
    this.loaded = false;

    this.expression = 'idle';
    this.speaking = false;
    this.mouthAmp = 0;

    // 输出
    this.imgA = null;
    this.imgB = null;
    this.mix = 0;
    this.frameName = 'base';

    // 眨眼调度
    this._blinkCountdown = 2.5 + Math.random() * 2.5;
    this._blinkStep = -1;
    this._blinkStepT = 0;
    this._breathT = Math.random() * BREATH_PERIOD_S;

    // idleLoop 逐帧
    this._idleFrameIdx = 0;
    this._idleFrameT = 0;

    // 淡入
    this._fadeFromImg = null;
    this._fadeT = FADE_S;
    this._curD = 'base';
  }

  async load() {
    try {
      const resp = await fetch(this.framesDir + 'manifest.json');
      if (resp.ok) this.manifest = Object.assign({}, DEFAULT_MANIFEST, await resp.json());
    } catch (e) { /* 用内置默认 */ }

    const names = new Set([
      ...this.manifest.mouthSequence,
      ...this.manifest.blinkSequence,
      ...Object.values(this.manifest.expressions),
      'breath_up',
    ]);
    if (this.manifest.idleLoop) {
      for (const n of this.manifest.idleLoop) names.add(n);
    }
    await Promise.all([...names].map(name => new Promise(resolve => {
      const img = new Image();
      img.onload = () => { this.images[name] = img; resolve(); };
      img.onerror = () => { console.warn('[frames] 帧加载失败:', name); resolve(); };
      img.src = this.framesDir + name + '.png';
    })));
    this.loaded = true;
    return this;
  }

  _img(name) { return this.images[name] || null; }

  setExpression(expr) {
    if (this.manifest.expressions[expr]) this.expression = expr;
  }

  setSpeaking(b) {
    this.speaking = !!b;
    if (!this.speaking) this.mouthAmp = 0;
  }

  setMouthAmp(v) {
    this.mouthAmp = Math.max(0, Math.min(1, v || 0));
  }

  _exprFrame() { return this.manifest.expressions[this.expression] || 'base'; }

  update(dt) {
    if (!this.loaded) return this;

    // 眨眼倒计时
    if (this._blinkStep < 0) {
      this._blinkCountdown -= dt;
      if (this._blinkCountdown <= 0) {
        this._blinkStep = 0;
        this._blinkStepT = 0;
      }
    } else {
      this._blinkStepT += dt;
      if (this._blinkStepT >= BLINK_STEP_S) {
        this._blinkStepT = 0;
        this._blinkStep++;
        if (this._blinkStep >= this.manifest.blinkSequence.length) {
          this._blinkStep = -1;
          this._blinkCountdown = 2.5 + Math.random() * 2.5;
        }
      }
    }

    // idleLoop 模式：逐帧推进
    const useIdleLoop = Array.isArray(this.manifest.idleLoop) && this.manifest.idleLoop.length > 0;
    if (useIdleLoop && !this.speaking && this._blinkStep < 0 && this.expression === 'idle') {
      this._idleFrameT += dt;
      const frameDur = 1 / (this.manifest.idleLoopFps || 12);
      while (this._idleFrameT >= frameDur) {
        this._idleFrameT -= frameDur;
        this._idleFrameIdx = (this._idleFrameIdx + 1) % this.manifest.idleLoop.length;
      }
      const idleName = this.manifest.idleLoop[this._idleFrameIdx];
      this.imgA = this._img(idleName);
      this.imgB = null;
      this.mix = 0;
      this.frameName = idleName;
      return this;
    }

    // 非 idleLoop 状态：决定目标帧 D
    let D;
    if (this.speaking && this.mouthAmp > 0.02) {
      const seq = this.manifest.mouthSequence;
      const idx = Math.round(this.mouthAmp * (seq.length - 1));
      D = seq[Math.max(0, Math.min(seq.length - 1, idx))];
    } else if (this._blinkStep >= 0 && this._blinkStep < this.manifest.blinkSequence.length) {
      D = this.manifest.blinkSequence[this._blinkStep];
    } else {
      D = this._exprFrame();
    }

    // idle 呼吸（旧模式）
    let breathMix = 0;
    if (!useIdleLoop && !this.speaking && this._blinkStep < 0 && this.expression === 'idle') {
      this._breathT += dt;
      const phase = (this._breathT % BREATH_PERIOD_S) / BREATH_PERIOD_S;
      breathMix = BREATH_BLEND_MAX * (0.5 - 0.5 * Math.cos(2 * Math.PI * phase));
      if (breathMix < 0.03) breathMix = 0;
    }

    // 淡入推进
    if (D !== this._curD) {
      this._fadeFromImg = this.imgA || this._img(this._curD);
      this._fadeT = 0;
      this._curD = D;
    }
    this._fadeT += dt;
    const k = Math.min(1, this._fadeT / FADE_S);

    const targetImg = this._img(D);
    if (breathMix > 0) {
      this.imgA = this._img('base');
      this.imgB = this._img('breath_up');
      this.mix = breathMix;
      this.frameName = 'breath';
    } else if (this._fadeFromImg && k < 1) {
      this.imgA = this._fadeFromImg;
      this.imgB = targetImg;
      this.mix = k;
      this.frameName = D;
    } else {
      this.imgA = targetImg;
      this.imgB = null;
      this.mix = 0;
      this.frameName = D;
    }
    return this;
  }
}
