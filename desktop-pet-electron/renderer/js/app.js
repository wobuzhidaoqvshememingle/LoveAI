/**
 * app.js
 * 主入口：初始化 PixiJS、加载角色、组装状态机/气泡/情绪/交互/WebSocket/设置面板。
 * 成品级：支持新 WS 事件格式、自然口型、丰富 idle 行为、关系阶段标签、设置面板。
 */

import { CharacterModel } from './model-loader.js';
import { StateMachine, PetState } from './state-machine.js';
import { Bubble } from './bubble.js';
import { EmotionSystem } from './emotion.js';
import { Interaction } from './interaction.js';
import { WsClient } from './ws-client.js';
import { SettingsPanel } from './settings-panel.js';
import { Atmosphere } from './atmosphere.js';
import { VoiceInput } from './voice-input.js';
import { AudioPlayer } from './audio-player.js';
import { DigitalHumanView } from './dh-view.js';
import { ttsSay } from './tts.js';                       // 2026-10-27 恢复 TTS 抽象层兜底（merge 丢失后重接）
import { generateTone as memoryTone } from './memory_continuity.js';  // 2026-10-27 恢复记忆连续性层

/* ==================== 全局状态 ==================== */
let app = null;            // PIXI.Application
let character = null;     // CharacterModel
let stateMachine = null;
let bubble = null;
let emotion = null;
let interaction = null;
let wsClient = null;
let settings = null;
let characterConfig = null;
let settingsPanel = null;
let relationshipTagEl = null;
let atmosphere = null;

// 语音双向（本任务新增）
let voiceInput = null;     // VoiceInput 实例
let audioPlayer = null;    // AudioPlayer 实例
let audioAmp = 0;          // 由 AudioPlayer 振幅驱动的口型 0..1
let _voiceBallSetState = null;  // 语音球状态设置函数（boot 内赋值）

// 实时数字人（可勾选模块，默认 off=2D）
let dhView = null;          // DigitalHumanView 实例

// B-22：cloud 数字人生成排队——ai_speak 连续到达时，避免每次都 spawn 一个 client.py 进程
let _dhBusy = false;
const _dhQueue = [];

// P0-4：沉浸式模式已永久砍掉（与桌宠定位冲突）。voiceBall 保留（voice-input 录音状态指示灯，默认 hidden）。
let voiceBall = null;

// ===== P0-1/P0-6 点击穿透命中测试 =====
let _lastMouseX = -1, _lastMouseY = -1;   // 最近一次光标窗口内坐标（force 解除后重判用）
let _mouseInside = false;                   // 光标是否在角色可见包围盒内
let _forceInteractive = false;             // 设置面板打开 / 拖拽期间强制窗口可交互
let _dragActive = false;
let _ctState = null;                        // 去重：null=未知, true=整窗穿透, false=可交互
// ===== P1-5 贴边停靠 =====
let _dockedSide = null;                     // null | 'left' | 'right'

// 说话口型状态
let speakingMouthT = 0;       // 说话时嘴巴相位
let mouthPatternTimer = 0;    // 口型模式切换计时器
let mouthPattern = { speed: 8, amplitude: 0.8, pause: false }; // 当前口型模式

// idle 行为状态
let idleTimer = 0;            // 累计 idle 时间（秒）
let lastInteractionTime = 0;  // 最后交互时间戳
let headTiltState = { active: false, angle: 0, target: 0, timer: 0 }; // 歪头
let swayState = { phase: 0, amplitude: 0 }; // 左右晃动
let mouseLeaveTimer = 0;      // 鼠标离开后眼神回正计时

/* ==================== 启动 ==================== */
async function boot() {
  // 1. 读取设置（主进程通过 preload 暴露）
  try {
    settings = (window.petAPI && await window.petAPI.getSettings()) || {};
  } catch (e) {
    console.warn('[app] 读取设置失败，使用默认值', e);
    settings = {};
  }

  // 2. 读取角色配置
  characterConfig = await loadCharacterConfig();
  if (!characterConfig) {
    console.error('[app] 角色配置加载失败');
    return;
  }

  // 3. 初始化 PixiJS（透明背景）
  // P0-2：画布尺寸跟随主进程小窗（默认 280x380），不再硬编码 400x600
  const stageEl = document.getElementById('stage');
  const CORNER_W = window.innerWidth || 280;
  const CORNER_H = window.innerHeight || 380;
  app = new PIXI.Application({
    width: CORNER_W,
    height: CORNER_H,
    transparent: true,                 // 关键：透明
    antialias: true,
    resolution: Math.min(window.devicePixelRatio || 1, 2),
    autoDensity: true,
    backgroundAlpha: 0,
    resizeTo: null,
  });
  stageEl.appendChild(app.view);

  // P0-3/P1-6：漂浮半透明感——写在 #stage 容器上（不用窗口级 setOpacity，避免透明窗口黑边）
  const savedOpacity = (settings.window && typeof settings.window.opacity === 'number')
    ? settings.window.opacity : 0.95;
  stageEl.style.opacity = String(savedOpacity);

  // 4. 初始化各子系统
  stateMachine = new StateMachine();
  bubble = new Bubble(document.getElementById('bubble'), { getAnchorRect: getCharacterHeadAnchor });
  emotion = new EmotionSystem(settings.behavior || {});
  relationshipTagEl = document.getElementById('relationship-tag');

  // 赛博氛围层（先加，在角色下层）
  atmosphere = new Atmosphere(app.stage);
  atmosphere.resize(CORNER_W, CORNER_H);

  character = new CharacterModel(app.stage);
  character.setViewport(CORNER_W, CORNER_H, { alignX: 'center', bottomMargin: 10 });
  await character.load(characterConfig);
  // 暴露到 window 方便外部脚本调试/截图
  window.__character = character;
  window.__app = app;

  // 应用启动时的设置：模型大小（slider 倍率，1.0 = 适配后的原始大小）
  const savedScale = settings.petScale || 1.0;
  if (savedScale !== 1.0) character.setScale(savedScale);

  // 应用启动时的设置：窗口置顶
  // B-20：真值在 settings.window.alwaysOnTop，兼容顶层旧键，默认 true
  const alwaysOnTop = settings.window?.alwaysOnTop ?? settings.alwaysOnTop ?? true;
  if (alwaysOnTop && window.petAPI && typeof window.petAPI.setAlwaysOnTop === 'function') {
    window.petAPI.setAlwaysOnTop(true);
  }

  interaction = new Interaction({
    canvasEl: app.view,
    model: character,
    stateMachine,
    emotion,
    bubble,
    characterConfig,
    // 点击随机到 IDLE（无表情动作）时，给个轻微弹跳保证有反馈
    onTap: () => {
      if (stateMachine.getState() === PetState.IDLE) character.pulse(0.06);
    },
    // P0-1：按下角色开始拖拽 → 强制窗口可交互（拖拽过程中光标移出角色也不切穿透）
    onDragStart: () => {
      _dragActive = true;
      _applyClickThrough(false);
    },
    // R3.3-76：拖动结束 -> 上行窗口坐标 + P1-5 贴边停靠 + 解除拖拽锁后重判穿透
    onDragEnd: () => {
      uplinkWindowPosition();
      doEdgeDock().then(() => {
        setTimeout(() => _refreshHitState(_lastMouseX, _lastMouseY), 60);
      });
    },
  });

  // 5. 创建设置面板
  settingsPanel = new SettingsPanel({
    container: document.getElementById('settings-mount'),
    settings,
    onSettingChange: handleSettingChange,
    onReload: () => window.location.reload(),
  });
  // P0-1：面板打开期间强制可交互（否则面板本身被穿透点不到）；关闭后按命中框重判
  const _spShowOrig = settingsPanel.show.bind(settingsPanel);
  settingsPanel.show = () => { _forceInteractive = true; _applyClickThrough(false); _spShowOrig(); };
  const _spHideOrig = settingsPanel.hide.bind(settingsPanel);
  settingsPanel.hide = () => {
    _spHideOrig();
    _forceInteractive = false;
    setTimeout(() => _refreshHitState(_lastMouseX, _lastMouseY), 60);
  };

  // 6. WebSocket（连不上也不阻塞）
  wsClient = new WsClient({
    url: (settings.ws && settings.ws.url) || 'ws://localhost:9876',
    reconnectInterval: (settings.ws && settings.ws.reconnectInterval) || 3000,
    onMessage: handleWsMessage,
    onStatus: (connected) => {
      // R3.3-76：连接建立后报到桌宠版本号，供主程序版本对齐校验
      if (connected && wsClient && typeof wsClient.sendHello === 'function') {
        const v = (window.petAPI && typeof window.petAPI.getVersion === 'function')
          ? window.petAPI.getVersion() : '0.0.0';
        wsClient.sendHello(v);
      }
    },
    // B-23：断连时 send 被丢弃 → 气泡提示一次（节流由 ws-client 内部控制）
    onDropWhenDisconnected: () => {
      if (bubble) bubble.show('未连接主程序，请先启动 LoveAI 主程序', 3000);
    },
  });
  wsClient.connect();

  // 7. 订阅状态变化 → 驱动表情
  stateMachine.onChange((oldS, newS, params) => {
    handleStateChange(oldS, newS, params);
  });

  // 8. 订阅托盘命令
  if (window.petAPI && typeof window.petAPI.onTrayCommand === 'function') {
    window.petAPI.onTrayCommand((cmd) => handleTrayCommand(cmd));
  }

  // 9. 订阅设置变化
  if (window.petAPI && typeof window.petAPI.onSettingsChanged === 'function') {
    window.petAPI.onSettingsChanged((s) => {
      settings = s || settings;
    });
  }

  // 9.1 B-34：主进程首次放行麦克风权限时弹一次 toast（3s 后自动消失，复用 Bubble）
  if (window.petAPI && typeof window.petAPI.onMicToast === 'function') {
    window.petAPI.onMicToast((info) => {
      if (bubble && info && info.message) bubble.show(info.message, 3000);
    });
  }

  // 9.5 P0-4：沉浸式模式已永久砍掉（DOM 元素已从 index.html 删除）。
  // 仅保留 voiceBall 作为录音状态指示灯（默认 hidden），录音入口为长按画布 500ms。
  voiceBall = document.getElementById('voice-ball');

  // 9.7 语音输入 + AI 语音播放（本任务核心）
  // 语音球状态样式切换：idle / recording / processing / speaking
  function voiceBallSetState(st) {
    if (!voiceBall) return;
    voiceBall.classList.remove('recording', 'processing', 'speaking');
    if (st === 'recording') voiceBall.classList.add('recording');
    else if (st === 'processing') voiceBall.classList.add('processing');
    else if (st === 'speaking') voiceBall.classList.add('speaking');
  }
  _voiceBallSetState = voiceBallSetState;

  audioPlayer = new AudioPlayer({
    onEnded: () => {
      audioAmp = 0;
      if (stateMachine && stateMachine.getState() === PetState.SPEAKING) {
        stateMachine.setState(PetState.IDLE);
      }
      voiceBallSetState('idle');
    },
    // 数字人模式：把 audio-player 算好的同一个 RMS 振幅转发给本地驱动 WS
    // （不另起第二套 TTS/音频分析链路）
    onAmp: (amp) => {
      if (dhView && dhView.isActive()) dhView.sendAmplitude(amp);
    },
  });

  // 实时数字人视图（off=不接管画面；local=连 WS 收 frame 画到 canvas）
  dhView = new DigitalHumanView({
    canvasEl: document.getElementById('dh-canvas'),
    badgeEl: document.getElementById('dh-badge'),
    stageEl: document.getElementById('stage'),
  });
  window.__dhView = dhView;  // 调试/CDP 检视用
  dhView.init();

  voiceInput = new VoiceInput({
    sendControl: (obj) => wsClient.send(obj),
    sendBinary: (buf) => wsClient.sendBinary(buf),
    onResult: (text, source) => {
      // 仅键盘降级路径会走到这里；真录音由后端转写后经 asr_result 回显
      const who = source === 'voice' ? '你说' : '你输入';
      bubble.show(who + '：' + text, 3500);
      wsClient.send({ event: 'user_text', text });
      voiceBallSetState('processing');
    },
    onStateChange: (st) => {
      voiceBallSetState(st === 'recording' ? 'recording' : 'idle');
    },
    onUnsupported: () => {
      console.warn('[app] 麦克风不可用，已降级为 prompt 键盘输入');
    },
  });

  // 点击中间语音球 → 开始一次输入
  voiceBall.addEventListener('click', (e) => {
    e.stopPropagation();
    voiceInput.start();
  });

  // B-21：角落模式下语音球 hidden（唯一录音入口点不到）。
  // 方案：在角落模式下，长按桌宠画布 500ms 触发 voiceInput.start()（toggle → 开始录音）；
  // mouseup 时若已触发则再调一次 start() toggle 回 stop。
  // 拖动意图（按下后移动 >5px）自动取消长按，避免拖拽时误触录音。
  const stageLongPressEl = document.getElementById('stage');
  let lpTimer = null;
  let lpFired = false;
  let lpStartX = 0, lpStartY = 0;
  stageLongPressEl.addEventListener('mousedown', (e) => {
    if (e.button !== 0) return;
    lpFired = false;
    lpStartX = e.clientX; lpStartY = e.clientY;
    lpTimer = setTimeout(() => {
      lpTimer = null;
      lpFired = true;
      if (voiceInput) voiceInput.start();
      if (bubble) bubble.show('录音中…松开结束', 1500);
    }, 500);
  });
  window.addEventListener('mousemove', (e) => {
    if (!lpTimer) return;
    const dx = Math.abs(e.clientX - lpStartX);
    const dy = Math.abs(e.clientY - lpStartY);
    if (dx > 5 || dy > 5) { clearTimeout(lpTimer); lpTimer = null; }
  });
  window.addEventListener('mouseup', () => {
    if (lpTimer) { clearTimeout(lpTimer); lpTimer = null; return; }
    // 长按已触发 → mouseup 时 toggle 停止录音
    if (lpFired) {
      lpFired = false;
      if (voiceInput) voiceInput.start();
    }
  });

  // 9.6 连续帧动画（R3.3-82）：
  // 旧的 5 张 PNG 跳切（base/blink/talk1/talk2/tilt → 已隐藏的 #portrait-img）已移除；
  // 嘴型/眨眼/呼吸/表情全部由 PIXI 层 ImageCharacter 内的 PetFrameAnimator 驱动，
  // 本函数保留为空以便主循环结构不变。
  function updateFrameAnimation(dt) { /* 连续帧已移入 ImageCharacter，此处不再操作 DOM 立绘 */ }

  // 10. 主循环
  app.ticker.add((ticker) => {
    const dt = ticker.deltaMS / 1000 || 0.016;
    atmosphere.update(dt);
    character.update(dt);
    character.updatePulse(dt);
    updateFrameAnimation(dt);

    const curState = stateMachine.getState();

    // ===== 口型同步（SPEAKING 状态，或音频正在播放） =====
    const audioPlaying = audioPlayer && audioPlayer.isPlaying();
    if (curState === PetState.SPEAKING || audioPlaying) {
      // 优先用真实音频振幅驱动口型；没有音频时退回随机自然口型
      if (audioPlaying) {
        audioAmp = audioPlayer.sample();
        // 振幅映射到嘴巴开合，留一点下限避免完全闭上
        character.setMouthOpen(Math.min(1, 0.1 + audioAmp * 1.2));
      } else {
        updateSpeakingMouth(dt);
      }
    } else {
      character.setMouthOpen(0);
      speakingMouthT = 0;
    }

    // ===== idle 行为丰富化 =====
    if (curState === PetState.IDLE) {
      idleTimer += dt;
      updateIdleBehaviors(dt);

      // 60 秒无交互进入睡眠
      if (idleTimer > 60 && !stateMachine._sleeping) {
        stateMachine._sleeping = true;
        stateMachine.setState(PetState.SLEEPING);
        bubble.show('盯着呢，你先忙', 999999); // 睡眠气泡持续显示
      }
    } else if (curState === PetState.SLEEPING) {
      // 睡眠状态下的呼吸更慢
      idleTimer += dt;
    } else {
      // 有动作时重置 idle 计时
      idleTimer = 0;
      stateMachine._sleeping = false;
      if (curState !== PetState.DRAGGING) {
        lastInteractionTime = performance.now();
      }
    }

    // ===== 鼠标离开后眼神回正 =====
    if (curState === PetState.IDLE || curState === PetState.SLEEPING) {
      mouseLeaveTimer += dt;
      // 鼠标 3 秒没动，眼神逐渐回正
      if (mouseLeaveTimer > 3) {
        character.setLookTarget(0, 0);
      }
    }
  });

  // 鼠标移动时重置鼠标离开计时
  window.addEventListener('mousemove', () => {
    mouseLeaveTimer = 0;
  });

  window.addEventListener('resize', () => {
    if (interaction) interaction.resize();
    if (!app) return;
    const w = window.innerWidth;
    const h = window.innerHeight;
    app.renderer.resize(w, h);
    if (atmosphere) atmosphere.resize(w, h);
    if (character) {
      character.setViewport(w, h, { alignX: 'center', bottomMargin: 10 });
    }
  });

  // ===== P0-1/P0-6：点击穿透命中测试 =====
  // 主进程 setIgnoreMouseEvents(true, {forward:true}) 下，穿透状态 mousemove 仍派发到渲染层。
  // 光标在角色包围盒内 → setClickThrough(false)（可交互，能拖/能点）；
  // 光标在透明空白处 → setClickThrough(true)（穿透到桌面图标）。
  window.addEventListener('mousemove', (e) => {
    _lastMouseX = e.clientX;
    _lastMouseY = e.clientY;
    _refreshHitState(e.clientX, e.clientY);
  });

  // ===== P0-5：右键菜单（设置面板内右键不拦截，避免影响面板原生行为） =====
  document.addEventListener('contextmenu', (e) => {
    if (settingsPanel && settingsPanel.isVisible() && settingsPanel._el.contains(e.target)) return;
    e.preventDefault();
    if (window.petAPI && typeof window.petAPI.showContextMenu === 'function') {
      window.petAPI.showContextMenu(e.screenX, e.screenY);
    }
  });

  console.log('[app] 桌宠启动完成，当前角色:', characterConfig.name, '缩放:', savedScale);
}

/* ==================== 说话口型自然化 ==================== */
function updateSpeakingMouth(dt) {
  mouthPatternTimer -= dt;

  // 每 0.2~0.5 秒随机切换一次口型模式
  if (mouthPatternTimer <= 0) {
    mouthPatternTimer = 0.2 + Math.random() * 0.3;
    // 随机选择模式：快说 / 慢说 / 停顿
    const r = Math.random();
    if (r < 0.15) {
      // 停顿一下
      mouthPattern = { speed: 0, amplitude: 0.1, pause: true };
    } else if (r < 0.55) {
      // 快说
      mouthPattern = { speed: 10 + Math.random() * 4, amplitude: 0.7 + Math.random() * 0.3, pause: false };
    } else {
      // 慢说
      mouthPattern = { speed: 5 + Math.random() * 3, amplitude: 0.5 + Math.random() * 0.3, pause: false };
    }
  }

  if (mouthPattern.pause) {
    // 停顿：嘴巴微张不动
    character.setMouthOpen(mouthPattern.amplitude * 0.3);
    return;
  }

  speakingMouthT += dt * mouthPattern.speed;
  // 用正弦波 + 高次谐波叠加，让张合不那么死板
  const s1 = (Math.sin(speakingMouthT) + 1) / 2;
  const s2 = (Math.sin(speakingMouthT * 2.7 + 1.3) + 1) / 2;
  let open = s1 * 0.7 + s2 * 0.3;
  // 加一点随机抖动
  open += (Math.random() - 0.5) * 0.08;
  open = Math.max(0, Math.min(1, open));
  character.setMouthOpen(0.15 + open * mouthPattern.amplitude);
}

/* ==================== idle 行为 ==================== */
function updateIdleBehaviors(dt) {
  // 偶尔轻轻歪头（角度随机 ±5度 ≈ ±0.087弧度），2秒恢复
  if (!headTiltState.active && Math.random() < dt * 0.08) {
    // 约每 12 秒触发一次
    headTiltState.active = true;
    headTiltState.target = (Math.random() - 0.5) * 0.15; // ±0.075 弧度 ≈ ±4.3度
    headTiltState.timer = 0;
  }
  if (headTiltState.active) {
    headTiltState.timer += dt;
    // 0~1秒歪过去，1~2秒恢复
    if (headTiltState.timer < 1) {
      headTiltState.angle += (headTiltState.target - headTiltState.angle) * dt * 4;
    } else {
      headTiltState.angle += (0 - headTiltState.angle) * dt * 3;
      if (headTiltState.timer > 2 && Math.abs(headTiltState.angle) < 0.005) {
        headTiltState.active = false;
        headTiltState.angle = 0;
      }
    }
    character.setRotation(headTiltState.angle);
  }

  // 小幅度左右晃动（叠加在呼吸上）
  swayState.phase += dt * 1.5;
  swayState.amplitude = 3; // 像素
  const swayX = Math.sin(swayState.phase) * swayState.amplitude;
  character.setOffsetX(swayX);
}

/* ==================== 工具 ==================== */
async function loadCharacterConfig() {
  try {
    const resp = await fetch('../config/characters.json');
    if (!resp.ok) throw new Error('http ' + resp.status);
    const all = await resp.json();
    // 优先用 settings 里指定的角色
    // 键名对齐：设置面板与默认值写入的是 pet.currentModel，读取必须用同一键
    // （原实现只读顶层 currentCharacter，永远取不到 → 一直回落 all.current 的静图）
    const curId = (settings && (settings.currentCharacter || (settings.pet && settings.pet.currentModel))) || all.current || (all.characters && all.characters[0].id);
    const found = (all.characters || []).find(c => c.id === curId) || all.characters[0];
    return found;
  } catch (e) {
    console.warn('[app] 读取 characters.json 失败，使用内置占位配置', e);
    return {
      id: 'placeholder',
      name: '小团',
      modelPath: '',
      tapLines: ['嗯？', '怎么啦~'],
      idleTalk: ['发呆中...'],
      motionGroups: {},
    };
  }
}

/* ==================== 状态变化 → 表情 ==================== */
function handleStateChange(oldS, newS, params = {}) {
  // 从睡眠醒来时，隐藏 Zzz 气泡
  if (oldS === PetState.SLEEPING && newS !== PetState.SLEEPING) {
    bubble.hide();
  }

  switch (newS) {
    case PetState.IDLE:
      character.setExpression('idle');
      character.setRotation(0);
      voiceBall.classList.remove('speaking');
      break;
    case PetState.THINKING:
      character.setExpression('thinking');
      voiceBall.classList.remove('speaking');
      break;
    case PetState.SPEAKING:
      character.setExpression('idle');
      speakingMouthT = 0;
      mouthPatternTimer = 0;
      voiceBall.classList.add('speaking');
      break;
    case PetState.HAPPY:
      character.setExpression('happy');
      character.pulse(0.09);          // 开心时Q弹一下
      voiceBall.classList.remove('speaking');
      break;
    case PetState.SURPRISED:
      character.setExpression('surprised');
      character.pulse(0.05);          // 惊讶时轻微一顿
      voiceBall.classList.remove('speaking');
      break;
    case PetState.SLEEPING:
      character.setExpression('sleeping');
      voiceBall.classList.remove('speaking');
      break;
    case PetState.DRAGGING:
      character.setExpression('surprised');
      break;
  }
}

/* ==================== WebSocket 消息处理 ==================== */
function handleWsMessage(type, data) {
  switch (type) {
    // 思考事件
    case 'thinking':
      stateMachine.setState(PetState.THINKING);
      if (data.text) {
        bubble.show(data.text, 3000);
      } else {
        bubble.show('...');
      }
      break;

    // 说话事件
    case 'speaking':
      stateMachine.setState(PetState.SPEAKING);
      if (data.text) {
        bubble.show(data.text, 4000);
      }
      // 说话时附带情绪
      if (data.emotion) {
        applyEmotion(data.emotion);
      }
      // 说话时附带关系阶段
      if (data.relationship_stage) {
        showRelationshipTag(data.relationship_stage);
      }
      break;

    // 情绪事件
    case 'emotion': {
      // R3.3-78：update 前后比对快照，判定本轮是忠诚涨还是好感涨，给不同桌宠表现
      const prevSnap = emotion.snapshot();
      emotion.update(data);
      const nextSnap = emotion.snapshot();
      // 如果 emotion 字段存在，切换表情
      if (data.emotion) {
        applyEmotion(data.emotion);
      }
      // 双轨表现分流：显式 metric 标记优先；其次看 detectRise 谁在涨
      const rise = emotion.detectRise(prevSnap, nextSnap);
      const tag = data.metric || rise.metric;
      if (tag === 'loyalty') {
        feedbackLoyaltyRise();   // 反制线：顺从姿态 + 顺从文案
      } else if (tag === 'affection') {
        feedbackAffectionRise(); // 引导线：亲昵姿态 + 亲昵文案
      }
      break;
    }

    // 关系阶段（单独作为字段推送时）
    case 'relationship_stage':
      if (data.relationship_stage) {
        showRelationshipTag(data.relationship_stage);
      } else if (typeof data === 'string') {
        showRelationshipTag(data);
      }
      break;

    // 连接确认
    case 'hello':
      console.log('[ws] LoveAI 握手成功:', data);
      break;

    // ---- 本任务新增：双向语音协议 ----
    // AI 说话：播放音频 + 显示文字
    case 'ai_speak': {
      stateMachine.setState(PetState.SPEAKING);
      const text = data.text || '';
      if (text) {
        bubble.show(text, 60000); // 长时间显示，音频结束后由 onEnded 回到 idle
      }
      if (data.emotion) applyEmotion(data.emotion);
      // 播放音频（没有 audio_url 也不报错，纯文字）
      if (audioPlayer) {
        audioPlayer.play(data.audio_url);
      }
      // 记忆连续性层：按好感度+记忆关键点反推当下语气（仅打日志，不改 bubble 文字）
      try {
        const mc = memoryTone({
          affinity: data.affinity ?? 50,
          keyPoints: data.memory_keys ?? [],
        });
        console.log('[memory_continuity]', mc.final_prompt);
      } catch (e) { console.warn('[mc]', e); }
      // TTS 抽象层兜底：后端没返 audio_url 时走占位/未来 BreezeTTS2 真引擎
      if (!data.audio_url && text) {
        ttsSay(text, data.emotion || 'normal', audioPlayer).catch(e => console.warn('[tts]', e));
      }
      _voiceBallSetState && _voiceBallSetState(data.audio_url ? 'speaking' : 'idle');

      // cloud 数字人模式：主进程 spawn client.py 生成；失败 fail-closed 回落 2D（不阻塞正常播放）
      // B-22：加排队，busy 时入队，前一句 exit 后再 spawn 下一句，避免并发 N 个 python 进程
      if (data.audio_url && dhView && dhView.mode === 'cloud'
          && window.petAPI && typeof window.petAPI.dhCloudGenerate === 'function') {
        _dhQueue.push({ audioUrl: data.audio_url });
        _dhProcessQueue();
      }
      break;
    }

    // 后端回传识别到的语音文本
    case 'asr_result': {
      const t = data.text || '';
      if (t) {
        bubble.show('你说：' + t, 3500);
      }
      break;
    }

    // AI 思考中
    case 'ai_thinking': {
      stateMachine.setState(PetState.THINKING);
      bubble.show(data.text || '...', 999999);
      _voiceBallSetState && _voiceBallSetState('processing');
      break;
    }

    // 后端推送语音球状态
    case 'speech_state': {
      const st = data.state || 'idle';
      _voiceBallSetState && _voiceBallSetState(st);
      break;
    }

    // 旧格式 action 事件
    case 'action':
      if (data.motion) {
        const motionUpper = data.motion.toUpperCase();
        if (PetState[motionUpper]) {
          stateMachine.setState(motionUpper);
        }
        character.playMotion(data.motion);
      }
      break;

    default:
      console.log('[ws] 消息类型:', type, data);
  }
}

/**
 * B-22：cloud 数字人生成队列消费。
 * busy 时跳过；取队首一条 spawn client.py，结束后再取下一条，避免并发多进程。
 */
function _dhProcessQueue() {
  if (_dhBusy || _dhQueue.length === 0) return;
  const item = _dhQueue.shift();
  _dhBusy = true;
  window.petAPI.dhCloudGenerate(item.audioUrl).then((r) => {
    if (!r || !r.ok) {
      console.warn('[dh] cloud 生成失败，保持 2D 口型:', r && r.reason);
      if (bubble) bubble.show('（数字人生成失败，已切回 2D）', 2500);
    } else {
      console.log('[dh] cloud 生成完成:', r);
    }
  }).catch((e) => {
    console.warn('[dh] cloud 调用异常:', e);
  }).finally(() => {
    _dhBusy = false;
    _dhProcessQueue();
  });
}

/** 根据情绪字符串切换表情 */
function applyEmotion(emotionStr) {  switch (emotionStr) {
    case 'happy':
      stateMachine.setState(PetState.HAPPY);
      character.setExpression('happy');
      break;
    case 'surprised':
      stateMachine.setState(PetState.SURPRISED);
      character.setExpression('surprised');
      break;
    case 'angry':
      // R7-G6a / 2.2：第 6 种表情——生气（Live2D F05=angry，不再借惊讶）
      stateMachine.setState(PetState.SURPRISED);
      character.setExpression('angry');
      character.pulse(0.04);
      break;
    case 'shy':
      // 害羞用开心表情
      stateMachine.setState(PetState.HAPPY);
      character.setExpression('happy');
      break;
    case 'neutral':
    default:
      // 回到 idle
      stateMachine.setState(PetState.IDLE);
      character.setExpression('idle');
      break;
  }
}

/* ==================== R3.3-78 双轨情感反馈（忠诚涨↔顺从 / 好感涨↔亲昵） ====================
 * 两套表达刻意不共用：
 *   忠诚上涨（反制线）→ 克制的低头颔首 + 顺从/服从式短句；
 *   好感上涨（引导线）→ 既有 HAPPY 撒欢姿态 + 亲昵/靠近式短句。
 */
const LOYALTY_RISE_LINES = ['嗯，这步走得稳', '没毛病，就这么办', '这波操作对路'];
const AFFECTION_RISE_LINES = ['看，有戏吧？', '这步踩对了，她松动了', '我就说嘛，慢慢来'];

/** 忠诚度上涨：顺从姿态——安静 IDLE + 小幅颔首低头，不撒欢 */
function feedbackLoyaltyRise() {
  if (!bubble || !stateMachine || !character) return;
  stateMachine.setState(PetState.IDLE);
  character.setExpression('idle');
  character.pulse(0.04); // 比 HAPPY 的 0.09 小一半，克制=顺从
  // 低头颔首：轻偏头后回正，220ms
  try { character.setRotation(-0.08); } catch (e) { /* noop */ }
  setTimeout(() => { try { character.setRotation(0); } catch (e) { /* noop */ } }, 220);
  const line = LOYALTY_RISE_LINES[Math.floor(Math.random() * LOYALTY_RISE_LINES.length)];
  bubble.show(line, 2600);
}

/** 好感度上涨：亲昵姿态——走既有 HAPPY 状态（Q弹 pulse 由 handleStateChange 触发） */
function feedbackAffectionRise() {
  if (!bubble || !stateMachine || !character) return;
  stateMachine.setState(PetState.HAPPY);
  character.setExpression('happy');
  const line = AFFECTION_RISE_LINES[Math.floor(Math.random() * AFFECTION_RISE_LINES.length)];
  bubble.show(line, 2600);
}

/** 显示关系阶段标签，3秒后淡出 */
function showRelationshipTag(stage) {
  if (!relationshipTagEl) return;
  relationshipTagEl.textContent = stage;
  relationshipTagEl.classList.remove('hidden', 'fading');
  // 触发重排重启动画
  void relationshipTagEl.offsetWidth;
  relationshipTagEl.classList.remove('fading');
  // 3秒后淡出（CSS animation relTagOut 3s）
  relationshipTagEl.classList.add('fading');
  // 动画结束后隐藏
  setTimeout(() => {
    relationshipTagEl.classList.add('hidden');
    relationshipTagEl.classList.remove('fading');
  }, 3100);
}

/* ==================== 设置变更处理 ==================== */
// R3.3-76：桌宠侧设置 -> 主程序 config.json pet 段 的点路径映射（白名单）
const UPLINK_KEY_MAP = {
  alwaysOnTop: 'window.alwaysOnTop',
  volume: 'pet.volume',
  currentCharacter: 'pet.currentModel',
  autoLaunch: 'system.autoLaunch',
};

function handleSettingChange(key, value) {
  // 更新本地设置缓存
  settings[key] = value;

  // 持久化到主进程（桌宠本地 userData）
  if (window.petAPI && typeof window.petAPI.setSetting === 'function') {
    window.petAPI.setSetting(key, value);
  }

  // R3.3-76：上行到主程序，回写共享配置，双端一致
  const dot = UPLINK_KEY_MAP[key];
  if (dot && wsClient && typeof wsClient.sendConfigUpdate === 'function') {
    wsClient.sendConfigUpdate({ [dot]: value });
  }

  // 立即生效的设置
  switch (key) {
    case 'petScale':
      character.setScale(value);
      break;
    case 'alwaysOnTop':
      if (window.petAPI && typeof window.petAPI.setAlwaysOnTop === 'function') {
        window.petAPI.setAlwaysOnTop(value);
      }
      break;
    case 'window.opacity': {
      // P0-3/P1-6：透明度写到 #stage 容器，不碰窗口级 setOpacity（避免黑边）
      const st = document.getElementById('stage');
      if (st) st.style.opacity = String(value);
      break;
    }
    // volume / autoLaunch / currentCharacter 由主进程或页面重载处理
  }

  console.log('[settings]', key, '=', value);
}

// R3.3-76：拖动结束后读取窗口最新屏幕坐标并上行共享配置（window.x / window.y）
async function uplinkWindowPosition() {
  try {
    if (!window.petAPI || typeof window.petAPI.getWindowPosition !== 'function') return;
    const [x, y] = await window.petAPI.getWindowPosition();
    if (wsClient && typeof wsClient.sendConfigUpdate === 'function') {
      wsClient.sendConfigUpdate({ 'window.x': Math.round(x), 'window.y': Math.round(y) });
      console.log('[window-move] uplink', x, y);
    }
  } catch (e) {
    /* 上行失败静默，不影响拖动体验 */
  }
}

/* ==================== P0-1/P0-6 点击穿透命中测试 ==================== */

/** 气泡锚点：角色头顶正上方 8px，水平居中（clamp 在窗口内，防止飞出） */
function getCharacterHeadAnchor() {
  if (!character || !character.view) return null;
  try {
    const b = character.view.getBounds();
    const halfBubble = 130; // .bubble max-width 260 / 2
    const cx = Math.min(Math.max(b.x + b.width / 2, halfBubble + 4), window.innerWidth - halfBubble - 4);
    const top = Math.max(4, b.y - 8);
    return { cx, top };
  } catch (e) { return null; }
}

/** 命中测试：光标(clientX/clientY)是否落在角色可见包围盒内（外扩 10px padding，不做逐像素 alpha） */
function _hitTestCharacter(cx, cy) {
  if (!character || !character.view) return false;
  try {
    const b = character.view.getBounds();
    const pad = 10;
    return cx >= b.x - pad && cx <= b.x + b.width + pad &&
           cy >= b.y - pad && cy <= b.y + b.height + pad;
  } catch (e) { return false; }
}

/** 去重后调用主进程 setClickThrough：true=整窗穿透（点得到桌面图标），false=窗口可交互 */
function _applyClickThrough(passthrough) {
  if (_ctState === passthrough) return;
  _ctState = passthrough;
  if (window.petAPI && typeof window.petAPI.setClickThrough === 'function') {
    try { window.petAPI.setClickThrough(passthrough); } catch (e) {}
  }
}

/** 每次 mousemove 评估：停靠态先检测弹出；否则按 force / 命中框 决定穿透 */
function _refreshHitState(cx, cy) {
  if (_dockedSide === 'left') {
    // 停靠左边：窗口左移，屏幕上只露右边缘 40px（对应窗口内 x ∈ [w-40, w]）
    if (cx >= window.innerWidth - 40) _undock();
    return;
  }
  if (_dockedSide === 'right') {
    // 停靠右边：窗口右移，屏幕上只露左边缘 40px（对应窗口内 x ∈ [0, 40]）
    if (cx <= 40) _undock();
    return;
  }
  if (_forceInteractive || _dragActive) { _applyClickThrough(false); return; }
  _mouseInside = _hitTestCharacter(cx, cy);
  _applyClickThrough(!_mouseInside); // 在角色上→可交互；在空白→穿透
}

/* ==================== P1-5 贴边停靠 ==================== */

/** 拖拽结束后：窗口贴左/右边缘 20px 内 → 吸附，只露出 40px 侧边条 */
async function doEdgeDock() {
  if (!window.petAPI || typeof window.petAPI.getWindowPosition !== 'function') return;
  try {
    const [x, y] = await window.petAPI.getWindowPosition();
    const w = window.innerWidth;
    const availW = window.screen.availWidth;
    const THRESH = 20, REVEAL = 40;
    if (x <= THRESH) {
      window.petAPI.setWindowPosition(-(w - REVEAL), y); // 左边吸：窗口左移，露 40px
      _dockedSide = 'left';
      _applyClickThrough(true);
    } else if ((x + w) >= (availW - THRESH)) {
      window.petAPI.setWindowPosition(availW - REVEAL, y); // 右边吸：窗口右移，露 40px
      _dockedSide = 'right';
      _applyClickThrough(true);
    } else {
      _dockedSide = null;
    }
  } catch (e) { /* 停靠失败静默 */ }
}

/** 光标进入露出的 40px 条带 → 弹出完整窗口 */
async function _undock() {
  if (!window.petAPI || typeof window.petAPI.getWindowPosition !== 'function') return;
  try {
    const [x, y] = await window.petAPI.getWindowPosition();
    const w = window.innerWidth;
    if (_dockedSide === 'left') {
      window.petAPI.setWindowPosition(0, y);
    } else if (_dockedSide === 'right') {
      window.petAPI.setWindowPosition(window.screen.availWidth - w, y);
    }
  } catch (e) { /* 弹出失败静默 */ }
  _dockedSide = null;
  _applyClickThrough(false);
}

/* ==================== 托盘命令 ==================== */

/**
 * B-04：托盘"切换角色"实际切换逻辑。
 * 读 config/characters.json，按当前 id 找下一个（循环），写回 settings，reload 页面加载新模型。
 */
async function switchNextCharacter() {
  try {
    const resp = await fetch('../config/characters.json');
    if (!resp.ok) throw new Error('http ' + resp.status);
    const all = await resp.json();
    const list = (all && all.characters) || [];
    if (list.length < 2) {
      if (bubble) bubble.show('没有其他角色了', 1500);
      return;
    }
    const curId = (settings && ((settings.pet && settings.pet.currentModel) || settings.currentCharacter))
               || all.current || list[0].id;
    const idx = list.findIndex((c) => c.id === curId);
    const next = list[(idx + 1 + list.length) % list.length];
    // 写回设置：嵌套真键 + 顶层旧键（双写兼容旧读路径与白名单）
    if (window.petAPI && typeof window.petAPI.setSetting === 'function') {
      try { window.petAPI.setSetting('pet.currentModel', next.id); } catch (e) {}
      try { window.petAPI.setSetting('currentCharacter', next.id); } catch (e) {}
    }
    if (bubble) bubble.show('切换到：' + (next.name || next.id), 2000);
    setTimeout(() => window.location.reload(), 450);
  } catch (e) {
    console.warn('[tray] 切换角色失败:', e);
    if (bubble) bubble.show('切换角色失败', 1500);
  }
}

function handleTrayCommand(cmd) {
  switch (cmd) {
    case 'toggle-settings':
      if (settingsPanel) {
        // show/hide 已被包装：打开时强制可交互，关闭后按命中框重判穿透
        if (settingsPanel.isVisible()) settingsPanel.hide();
        else settingsPanel.show();
      }
      break;
    case 'toggle-immersive':
      // P0-4：沉浸式已砍，no-op
      console.warn('[tray] toggle-immersive 已废弃');
      break;
    case 'next-character':
      // B-04：托盘"切换角色"实际切换——读 characters.json，切到下一个 id，写回 settings 后 reload
      switchNextCharacter();
      break;
    case 'quit':
      wsClient && wsClient.disconnect();
      break;
    default:
      console.log('[tray] 未知命令:', cmd);
  }
}

/* ==================== 启动 ==================== */
boot().catch((e) => console.error('[app] 启动失败:', e));
