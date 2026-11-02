// tts.js — TTS 抽象层（引擎可替换，不绑死模型）
// 桌面宠物 renderer 版（ES module，与 app.js 现有 import 风格一致）
//
// 融合定位：桌宠已有 audio-player.js 播后端返回的 audio_url。
// 本模块只做"无 audio_url 时的客户端兜底 TTS"，不另起第二套音频链路。
// 后端已返 audio_url → 走 audioPlayer.play（现状不变）
// 后端没返 audio_url（纯文字 ai_speak）→ 走 tts.say 占位/未来 BreezeTTS2

let engine = "placeholder";

export function setTtsEngine(name) {
  engine = name;
  console.log('[tts] 引擎切换到:', name);
}

function placeholderSay(text, emotion) {
  const map = { happy: '轻快', sad: '低沉', angry: '急促', shy: '温柔', normal: '平稳' };
  return {
    engine: 'placeholder',
    text, emotion,
    tone: map[emotion] || '平稳',
    note: `[占位TTS] 用${map[emotion]||'平稳'}语气读: "${text}"`,
  };
}

// 真 BreezeTTS2：POST 本地 9880 服务，2s 超时，不可达即回退占位（2026-10-27 由 TODO 注释改为真实 fetch+兜底）
async function breezeSay(text, emotion) {
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 2000);
    const resp = await fetch('http://127.0.0.1:9880/tts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, emotion }),
      signal: ctrl.signal,
    });
    clearTimeout(timer);
    if (!resp.ok) throw new Error('http ' + resp.status);
    const blob = await resp.blob();
    if (!blob || !blob.size) throw new Error('empty blob');
    return {
      engine: 'breeze',
      text, emotion,
      tone: '服务端合成',
      audioBlob: blob,
      note: `[BreezeTTS2] 服务端合成 ${blob.size}B`,
    };
  } catch (e) {
    console.log('[tts] BreezeTTS2(9880) 不可达，回退占位:', (e && e.message) || e);
    return placeholderSay(text, emotion);
  }
}

export async function ttsSay(text, emotion = 'normal', audioPlayer = null) {
  if (!text) return null;
  console.log('[tts.say]', text, emotion);
  const r = engine === 'breeze' ? await breezeSay(text, emotion) : placeholderSay(text, emotion);
  // 真引擎出了音频 blob → 经 audioPlayer 真播（与后端 audio_url 同一播放链路）
  if (r.audioBlob && audioPlayer && typeof URL !== 'undefined' && URL.createObjectURL) {
    try {
      audioPlayer.play(URL.createObjectURL(r.audioBlob));
    } catch (e) {
      console.warn('[tts] blob 播放失败:', e);
    }
  } else if (!audioPlayer) {
    console.log('[audio-player-fallback]', r.note);
  }
  return r;
}
