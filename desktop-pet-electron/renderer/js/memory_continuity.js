// memory_continuity.js — 「扮演昨天的自己」记忆连续性层
// 读 memory（好感度 + 记忆关键点）→ 反推角色当下语气参数
// 桌面宠物 renderer 版（ES module）

function intimacyFromAffinity(a) {
  if (a >= 80) return { level: '亲密', address: '亲爱的', speed: '快' };
  if (a >= 60) return { level: '熟络', address: '名字', speed: '中等偏快' };
  if (a >= 40) return { level: '认识', address: '同学', speed: '中等' };
  return { level: '陌生', address: '您', speed: '慢' };
}

function toneFromMemories(keys) {
  const adj = [];
  for (const k of keys) {
    if (k.includes('加班')) adj.push({ factor: '心疼', tone: '温柔关心' });
    if (k.includes('吵架')) adj.push({ factor: '刚和好', tone: '小心翼翼' });
    if (k.includes('约会')) adj.push({ factor: '升温中', tone: '暧昧' });
    if (k.includes('喜欢猫')) adj.push({ factor: '投其所好', tone: '主动提猫' });
  }
  return adj;
}

export function generateTone(memory) {
  const base = intimacyFromAffinity(memory.affinity || 0);
  const adj = toneFromMemories(memory.keyPoints || []);
  return {
    affinity: memory.affinity,
    base_tone: base.level,
    address: base.address,
    speed: base.speed,
    adjustments: adj,
    final_prompt: `用${base.speed}、${base.level}的语气叫"${base.address}"` +
      (adj.length ? `，注意：${adj.map(a => a.tone).join('、')}` : ''),
  };
}
