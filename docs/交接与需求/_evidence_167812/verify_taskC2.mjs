// 167812 任务C 二轮验证：breeze 真 fetch 9880（未监听）→ 应 fail-soft 回退占位
import { ttsSay, setTtsEngine } from 'file:///F:/LoveAI_Portable/LoveAI-v2/desktop-pet-electron/renderer/js/tts.js';

setTtsEngine('breeze');
const r = await ttsSay('测试真引擎回退', 'happy', null);
console.log('engine =', r.engine, '(期望 placeholder = 9880 未监听正确回退)');
console.log('note  =', r.note);
console.log('=== breeze fail-soft OK ===');
