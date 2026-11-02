// tts.js — TTS 抽象层（引擎可替换，不绑死模型）
// 设计：renderer/js/tts.say(text, emotion)
// - 情绪从 emotion.js 传入
// - 音频喂 audio-player.js
// - 引擎可替换：占位引擎/真 BreezeTTS2/其他 TTS 都接同一接口

const tts = (() => {
  // 当前引擎（占位），以后换成 BreezeTTS2 API 调用
  let engine = "placeholder";

  function setEngine(name) {
    engine = name;
    console.log(`[tts] 引擎切换到: ${name}`);
  }

  // 占位引擎：把文本+情绪拼成合成音频描述
  function placeholderSay(text, emotion) {
    const emotionMap = {
      happy: "轻快",
      sad: "低沉",
      angry: "急促",
      shy: "温柔",
      normal: "平稳",
    };
    const tone = emotionMap[emotion] || "平稳";
    return {
      engine: "placeholder",
      text: text,
      emotion: emotion,
      tone: tone,
      audioBlob: null, // 真引擎会填 Blob
      note: `[占位] 用${tone}语气读: "${text}"`,
    };
  }

  // 真 BreezeTTS2 接口（未来接入，现在空壳）
  async function breezeSay(text, emotion) {
    // TODO: fetch("http://127.0.0.1:9880/tts", {json:{text,emotion}})
    //       .then(r=>r.blob()) → audioBlob
    console.log("[tts] BreezeTTS2 未接入，回退占位");
    return placeholderSay(text, emotion);
  }

  // 主入口
  async function say(text, emotion = "normal") {
    console.log(`[tts.say] text="${text}" emotion=${emotion}`);
    let result;
    if (engine === "breeze") {
      result = await breezeSay(text, emotion);
    } else {
      result = placeholderSay(text, emotion);
    }
    // 喂给 audio-player.js（未来真播）
    if (typeof audioPlayer !== "undefined" && result.audioBlob) {
      audioPlayer.play(result.audioBlob);
    } else {
      console.log(`[audio-player] (占位) ${result.note}`);
    }
    return result;
  }

  return { say, setEngine };
})();

// Node 自测（浏览器里不跑这段）
if (typeof module !== "undefined" && require.main === module) {
  (async () => {
    console.log("=== 自测 1: 默认占位引擎 ===");
    let r = await tts.say("今天好开心", "happy");
    console.log(JSON.stringify(r, null, 2));

    console.log("\n=== 自测 2: 切换引擎到 breeze（未接入回退占位） ===");
    tts.setEngine("breeze");
    r = await tts.say("我想你了", "shy");
    console.log(JSON.stringify(r, null, 2));
  })();
}
