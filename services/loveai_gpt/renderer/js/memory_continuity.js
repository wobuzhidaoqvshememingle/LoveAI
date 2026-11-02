// memory_continuity.js — 「扮演昨天的自己」记忆连续性层
// 借鉴抖音大肥鱼：好感度 + 记忆关键点反推角色当下语气
// 输入：memory（好感度 + 历史关键点）
// 输出：当下语气参数（语速/亲近度/称呼/口头禅）

const memoryContinuity = (() => {

  // 好感度 → 亲近度
  function intimacyFromAffinity(affinity) {
    if (affinity >= 80) return { level: "亲密",称呼: "亲爱的", 语速: "快", 称呼备注: "直接叫名字或昵称" };
    if (affinity >= 60) return { level: "熟络", 称呼: "名字", 语速: "中等偏快", 称呼备注: "叫名字" };
    if (affinity >= 40) return { level: "认识", 称呼: "名字+同学", 语速: "中等", 称呼备注: "礼貌" };
    return { level: "陌生", 称呼: "您", 语速: "慢", 称呼备注: "客气" };
  }

  // 记忆关键点 → 语气调整
  function toneFromMemories(memories) {
    let adjustments = [];
    for (const m of memories) {
      if (m.includes("她加班")) adjustments.push({ factor: "心疼", tone: "温柔关心" });
      if (m.includes("吵架")) adjustments.push({ factor: "刚和好", tone: "小心翼翼" });
      if (m.includes("约会")) adjustments.push({ factor: "升温中", tone: "暧昧" });
      if (m.includes("她提过喜欢猫")) adjustments.push({ factor: "投其所好", tone: "主动提猫" });
    }
    return adjustments;
  }

  // 主入口：读 memory → 生成当下语气
  function generateTone(memory) {
    const base = intimacyFromAffinity(memory.affinity);
    const adj = toneFromMemories(memory.keyPoints);
    return {
      affinity: memory.affinity,
      base_tone: base.level,
      address: base.称呼,
      speed: base.语速,
      adjustments: adj,
      final_prompt: `用${base.语速}、${base.level}的语气叫"${base.称呼}"${adj.length ? '，注意：' + adj.map(a=>a.tone).join('、') : ''}`,
    };
  }

  return { generateTone };
})();

// 自测
if (typeof module !== "undefined" && require.main === module) {
  console.log("=== 自测 1: 好感度 30，刚认识 ===");
  console.log(JSON.stringify(memoryContinuity.generateTone({
    affinity: 30,
    keyPoints: ["第一次聊天"]
  }), null, 2));

  console.log("\n=== 自测 2: 好感度 75，刚吵过架和好 ===");
  console.log(JSON.stringify(memoryContinuity.generateTone({
    affinity: 75,
    keyPoints: ["昨天吵架", "她提过喜欢猫", "上周约会"]
  }), null, 2));
}
