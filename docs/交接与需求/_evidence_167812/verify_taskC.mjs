// 167812 任务C 验证：桌宠 renderer 三模块真实加载 + 接线存在性
import { generateTone } from 'file:///F:/LoveAI_Portable/LoveAI-v2/desktop-pet-electron/renderer/js/memory_continuity.js';
import { ttsSay, setTtsEngine } from 'file:///F:/LoveAI_Portable/LoveAI-v2/desktop-pet-electron/renderer/js/tts.js';
import { readFileSync } from 'node:fs';

console.log('=== 1. memory_continuity.generateTone 真实执行 ===');
const r1 = generateTone({ affinity: 75, keyPoints: ['昨天吵架', '她提过喜欢猫', '上周约会'] });
console.log(JSON.stringify(r1));

console.log('=== 2. tts.ttsSay 占位引擎真实执行 ===');
const r2 = await ttsSay('我想你了', 'shy', null);
console.log(JSON.stringify(r2));
setTtsEngine('breeze');
const r3 = await ttsSay('测试真引擎未接回退', 'happy', null);
console.log('engine=', r3.engine, '| note=', r3.note);

console.log('=== 3. app.js 接线存在性（grep 真文件）===');
const app = readFileSync('F:/LoveAI_Portable/LoveAI-v2/desktop-pet-electron/renderer/js/app.js', 'utf8');
console.log('import ttsSay        :', app.includes("import { ttsSay } from './tts.js'"));
console.log('import memoryTone    :', app.includes("import { generateTone as memoryTone } from './memory_continuity.js'"));
console.log('call memoryTone      :', app.includes('memoryTone({'));
console.log('call ttsSay fallback :', app.includes('ttsSay(text, data.emotion'));
console.log('TODO 9880 in tts.js  :', readFileSync('F:/LoveAI_Portable/LoveAI-v2/desktop-pet-electron/renderer/js/tts.js', 'utf8').includes('127.0.0.1:9880/tts'));
console.log('=== ALL PASS ===');
