# -*- coding: utf-8 -*-
"""
cybergf 桌宠动作帧批量生成脚本（ComfyUI API 版，img2img 模式）
目标: 1000 帧
用法：
  1. 先装好 ComfyUI 并启动: python main.py --lowvram --port 8188
  2. 再跑本脚本: python cybergf_sd_batch_gen.py
输出: frames_auto/ 目录下所有帧 + manifest.json
"""
import json, os, time, urllib.request, urllib.parse, shutil
from pathlib import Path
from PIL import Image

# ============ 配置 ============
COMFY_URL = "http://127.0.0.1:8188"
PROJ = Path(__file__).resolve().parents[1]  # LoveAI-v2 工程根（scripts 的上一级）
BASE_IMG = str(PROJ / "desktop-pet-electron" / "assets" / "models" / "cybergf" / "character_fullbody.png")
OUT_DIR = str(PROJ / "desktop-pet-electron" / "assets" / "models" / "cybergf" / "frames_auto")
# ComfyUI 与 LoveAI-v2 同级（同在 LoveAI_Portable 下），从脚本位置推导，不再写死盘符
COMFY_INPUT_DIR = str(PROJ.parent / "ComfyUI" / "input")
COMFY_OUTPUT_DIR = str(PROJ.parent / "ComfyUI" / "output")
MODEL = "v1-5-pruned-emaonly.safetensors"
SEED = 42
DENOISE = 0.35  # img2img 低denoising保持角色一致
STEPS = 15
CFG = 7
WIDTH = 384
HEIGHT = 672

POS_BASE = ("red and black ancient Chinese hanfu, off-shoulder sheer gauze dress, "
            "plum blossom hairpin, black high bun, red lips, ancient Chinese style, "
            "full body, standing, masterpiece, best quality, detailed")
NEG = ("low quality, worst quality, deformed, blurry, cropped, bad anatomy, extra limbs, "
       "deep V, red pom-pom, modern clothing, western dress, "
       "text, characters, watermark, signature, logo, pseudo-characters, garbled characters, "
       "distorted face, extra fingers")

# 基准图在 ComfyUI input 里的文件名
BASE_IMG_NAME = "cybergf_ref_384x672.png"

# ============ 帧清单（总共 1000 帧）============
FRAMES = []

# --- 1. idle 呼吸循环 100帧 (idle_000 ~ idle_099) ---
# 两个完整呼吸周期，每周期50帧
for cycle in range(2):
    for i in range(50):
        idx = cycle * 50 + i
        if i < 15:
            p = i / 15.0
            action = f"gradual chest rise, breath in, shoulders slowly lift, subtle body sway, phase {i+1}/15"
        elif i < 25:
            action = "chest at peak, hold breath, hair gently swaying in breeze, serene expression"
        elif i < 40:
            p = (i - 25) / 15.0
            action = f"gradual chest fall, breath out, shoulders slowly lower, relaxing, phase {i-24}/15"
        else:
            action = "return to neutral standing, arms relaxed at sides, slight weight shift"
        FRAMES.append((f"idle_{idx:03d}", action))

# --- 2. 眨眼 20帧 (blink_000 ~ blink_019) ---
# 两次眨眼，每次10帧
blink_cycle = [
    "eyes fully open, calm gaze",
    "eyes fully open",
    "eyes slightly squinted",
    "eyes narrowing",
    "eyes half closed",
    "eyes almost closed, eyelashes visible",
    "eyes fully closed",
    "eyes half opening",
    "eyes slightly open",
    "eyes fully open again",
]
for cycle in range(2):
    for i, phase in enumerate(blink_cycle):
        FRAMES.append((f"blink_{cycle*10+i:03d}", phase))

# --- 3. 说话嘴型 50帧 (mouth_000 ~ mouth_049) ---
# 元音/辅音过渡的细嘴型
mouth_sequence = [
    "lips closed neutral, resting face",
    "lips slightly parted, breath intake",
    "mouth opening small, saying 'ah' softly",
    "mouth open medium, saying 'ah'",
    "mouth open wide, saying 'ah' clearly",
    "lips rounding, saying 'oh'",
    "lips puckered forward, saying 'oo'",
    "lips spreading wide, saying 'ee'",
    "mouth corner pulling up, saying 'smile'",
    "lips pressing together, saying 'mm'",
    "tongue touching teeth, saying 'th'",
    "lips pursed, saying 'p'",
    "teeth slightly visible, saying 's'",
    "lips opening, saying 'a' again",
    "mouth wide, saying 'ah'",
    "lips rounded, saying 'o'",
    "jaw dropping slightly, saying 'oh'",
    "lips closing gradually",
    "lips nearly closed",
    "lips closed, returning to neutral",
]
# 重复2.5遍凑50帧
for rep in range(2):
    for i, phase in enumerate(mouth_sequence):
        FRAMES.append((f"mouth_{rep*20+i:03d}", phase))
# 额外10帧
extra_mouth = [
    "lips slightly parted, starting to speak",
    "mouth open small",
    "mouth open medium",
    "lips rounding",
    "lips puckered",
    "lips spreading",
    "teeth visible in speech",
    "lips pressing",
    "lips closing",
    "lips closed neutral",
]
for i, phase in enumerate(extra_mouth):
    FRAMES.append((f"mouth_{40+i:03d}", phase))

# --- 4. 表情切换 8种 × 20帧 = 160帧 ---
expressions = {
    "happy": [
        "neutral calm face", "slight smile forming at corners", "gentle smile, eyes softening",
        "warm smile, eyes crinkling slightly", "broad smile, cheeks lifting",
        "big happy smile, eyes crescent shaped", "laughing openly, eyes closed in joy",
        "happy glow, relaxed features", "smiling softly, content", "returning toward neutral",
        "neutral face", "smile returning", "gentle happy expression", "warm eyes",
        "soft smile, head tilting slightly", "happy, blushing faintly", "content smile",
        "peaceful happy expression", "smiling gently", "neutral resting face",
    ],
    "surprised": [
        "neutral face", "eyes slightly widening", "eyebrows rising", "eyes wide, mouth slightly open",
        "shocked expression, eyes wide open", "very surprised, mouth open round",
        "astonished, hands maybe flying up", "wide eyes, gasping", "stunned expression",
        "recovering from surprise, eyes still wide", "calming down, mouth closing",
        "eyes returning to normal", "neutral again", "slight surprise still",
        "mildly surprised", "curious surprised look", "raised eyebrow",
        "half smile surprise", "returning to neutral", "neutral calm face",
    ],
    "thinking": [
        "neutral facing forward", "head tilting slightly to right", "looking away to the side",
        "eyes looking up in thought", "hand rising slowly near chin", "finger touching chin, thoughtful pose",
        "other hand on hip, considering", "gazing into distance, deep in thought",
        "head resting on hand, pondering", "eyes narrowed slightly, thinking",
        "raising index finger, having idea", "lightbulb moment, eyes brightening",
        "nodding slowly, understanding", "lowering hand from chin", "returning to upright",
        "eyes refocusing forward", "neutral thinking pose", "slight frown of concentration",
        "relaxed thinking expression", "neutral facing forward",
    ],
    "shy": [
        "neutral face", "eyes looking down slightly", "cheeks blushing faintly",
        "eyes averted to side", "looking down, covering mouth slightly with hand",
        "very shy, eyes cast down", "peeking up from under lashes", "blushing deeper, looking away",
        "hand pulling hair behind ear, shy gesture", "head tilted down, shoulders slightly curled",
        "glancing sideways quickly", "returning gaze forward", "still blushing",
        "shy smile forming", "covering mouth with sleeve", "looking up through lashes",
        "blushing pink cheeks", "shy expression, eyes soft", "calming down",
        "neutral face, blush fading",
    ],
    "angry": [
        "neutral face", "eyebrows furrowing slightly", "frowning, annoyed expression",
        "angry glare, eyes narrowing", "very angry, brows deeply furrowed",
        "jaw clenched, looking away", "crossing arms, huffing", "turning head away in anger",
        "side-eye glare, annoyed", "pouting slightly, displeased",
        "slightly calming, brow relaxing", "fading frown", "still annoyed, slight pout",
        "neutral-ish expression", "breathing out slowly", "composing face",
        "normalizing expression", "slight residual frown", "relaxing brows",
        "neutral face",
    ],
    "sad": [
        "neutral face", "mouth corners turning down", "eyes looking down, sorrowful",
        "slight frown, sad expression", "eyes glistening, tears forming",
        "tear rolling down cheek, sad", "head drooping slightly", "shoulders slumping, dejected",
        "wiping eye with back of hand", "looking away, melancholy", "eyes downcast, lonely",
        "gazing into distance, sad", "sighing slowly", "composing expression",
        "tear drying, sniffing slightly", "returning gaze forward", "neutral sad face",
        "pensive sorrow", "soft sad expression", "neutral face",
    ],
    "sleepy": [
        "neutral face, alert", "eyes drooping slightly", "blinking slowly",
        "yawning, mouth wide open", "eyes closing, drowsy", "head tilting to side, sleepy",
        "rubbing eye with fist", "heavy eyelids, struggling to stay awake",
        "nodding off, head dropping", "catching self, jerking awake",
        "shaking head to stay awake", "blinking rapidly", "eyes heavy again",
        "yawning again, covering mouth", "shoulders relaxing, sleepy", "leaning slightly",
        "eyes half closed, drowsy", "struggling to keep eyes open", "catching self",
        "trying to look alert",
    ],
    "playful": [
        "neutral face", "slight mischievous smile", "winking one eye, playful",
        "grinning cheekily", "tilting head, playful challenge", "raising eyebrows suggestively",
        "finger to lips, shushing playfully", "cheeky grin, eyes sparkling", "posing confidently",
        "laughing mischievously", "playful pout, teasing", "biting lower lip, playful",
        "waving hand, come hither gesture", "dramatic pose, hands on hips", "smirking sideways",
        "eye roll, playful exasperation", "giggling, hand covering mouth", "playful bow",
        "twirling hair finger, coy", "neutral face",
    ],
}
for expr_name, phases in expressions.items():
    for i, phase in enumerate(phases):
        FRAMES.append((f"{expr_name}_{i:03d}", phase))

# --- 5. 转头/身体微动 100帧 (turn_000 ~ turn_099) ---
# 左右转头 + 身体微转动
for i in range(100):
    if i < 25:
        angle = i * 3  # 0 -> 72 deg left
        action = f"head slowly turning left, body slightly following, angle {angle} degrees"
    elif i < 50:
        angle = (49 - i) * 3 + 72  # 72 -> 0 deg
        action = f"head returning to center, body straightening, angle {angle} degrees"
    elif i < 75:
        angle = (i - 50) * 3  # 0 -> 75 deg right
        action = f"head turning right, slight body twist, angle {angle} degrees"
    else:
        angle = (99 - i) * 3 + 75  # 75 -> 0
        action = f"head returning to center, standing straight, angle {angle} degrees"
    FRAMES.append((f"turn_{i:03d}", action))

# --- 6. 手臂动作 100帧 (arm_000 ~ arm_099) ---
# [已注释 - 本次收窄到430帧]
# for i in range(100):
#     if i < 30:
#         p = i / 30.0
#         action = f"right arm slowly rising from side to shoulder height, graceful movement, phase {i+1}/30"
#     elif i < 50:
#         p = (i - 30) / 20.0
#         action = f"arm lowering back to side, flowing motion, phase {i-29}/20"
#     elif i < 75:
#         p = (i - 50) / 25.0
#         action = f"left sleeve sweeping across body, fabric flowing, dance-like arm movement, phase {i-49}/25"
#     else:
#         p = (i - 75) / 25.0
#         action = f"hands moving to hips, confident pose, arms akimbo, phase {i-74}/25"
#     FRAMES.append((f"arm_{i:03d}", action))

# --- 7. 头发飘动 100帧 (hair_000 ~ hair_099) ---
# [已注释 - 本次收窄到430帧]
# for i in range(100):
#     if i < 20:
#         action = f"hair gently swaying in soft breeze, strands moving slightly, frame {i+1}/20"
#     elif i < 40:
#         action = f"breeze picking up, hair flowing more, ribbons trailing, frame {i-19}/20"
#     elif i < 60:
#         action = f"stronger wind, hair streaming behind, dramatic motion, frame {i-39}/20"
#     elif i < 80:
#         action = f"wind calming, hair settling back, strands returning, frame {i-59}/20"
#     else:
#         action = f"hair at rest, slight movement, serene, frame {i-79}/20"
#     FRAMES.append((f"hair_{i:03d}", action))

# --- 8. 走路循环 100帧 (walk_000 ~ walk_099) ---
# [已注释 - 本次收窄到430帧]
# for cycle in range(2):
#     for i in range(50):
#         idx = cycle * 50 + i
#         if i < 10:
#             action = f"right leg stepping forward, left arm swinging forward, walking cycle, frame {i+1}/10"
#         elif i < 20:
#             action = f"right leg at full stride, body at lowest point of gait, walking, frame {i-9}/10"
#         elif i < 30:
#             action = f"left leg stepping forward, right arm swinging forward, natural walking, frame {i-19}/10"
#         elif i < 40:
#             action = f"left leg at full stride, arms in natural swing, walking elegantly, frame {i-29}/10"
#         else:
#             action = f"transition step, body centered, walking cycle continuing, frame {i-39}/10"
#         FRAMES.append((f"walk_{idx:03d}", action))

# --- 9. 坐下/起身 100帧 (sit_000 ~ sit_099) ---
# [已注释 - 本次收窄到430帧]
# for i in range(100):
#     if i < 50:
#         if i < 10:
#             action = "standing upright, preparing to sit, knees slightly bending"
#         elif i < 20:
#             action = "lowering body slowly, knees bending, hands reaching for skirt"
#         elif i < 30:
#             action = "continuing to lower, half-way sitting, skirt spreading"
#         elif i < 40:
#             action = "settling into seated position, adjusting posture"
#         else:
#             action = "seated comfortably, hands on lap, composed sitting pose"
#     else:
#         j = i - 50
#         if j < 10:
#             action = "seated, pushing up from surface, preparing to stand"
#         elif j < 20:
#             action = "rising, knees straightening, body lifting"
#         elif j < 30:
#             action = "continuing to stand, nearly upright, adjusting skirt"
#         elif j < 40:
#             action = "standing tall, smoothing dress, returning to full height"
#         else:
#             action = "fully standing, composed posture, arms at sides"
#     FRAMES.append((f"sit_{i:03d}", action))

# --- 10. 其它微动 170帧 (micro_000 ~ micro_169) ---
# [已注释 - 本次收窄到430帧]
# micro_actions = [
#     "fingers twitching slightly, resting hands",
#     "hand adjusting sleeve cuff",
#     "fingers brushing hair behind ear",
#     "hand touching plum blossom hairpin",
#     "fingers tracing collar edge",
#     "hand adjusting skirt fabric",
#     "fingers interlacing in front",
#     "hand resting on arm gently",
#     "fingers curling slightly",
#     "hand reaching forward slightly",
#     "shifting weight to left foot",
#     "shifting weight to right foot",
#     "body leaning slightly forward",
#     "body leaning slightly back",
#     "hips shifting subtly",
#     "shoulders rolling gently",
#     "chest expanding, deep breath",
#     "body relaxing completely",
#     "slight crouch, knees bending",
#     "standing taller, stretching",
#     "head tilting left slightly",
#     "head tilting right slightly",
#     "head looking down modestly",
#     "head looking up dreamily",
#     "head turning to profile left",
#     "head turning to profile right",
#     "head nodding slowly",
#     "head shaking slightly no",
#     "head resting on shoulder",
#     "chin tilting up proudly",
#     "gazing forward serenely",
#     "gazing to left distance",
#     "gazing to right distance",
#     "looking down demurely",
#     "looking up wistfully",
#     "eyes darting left quickly",
#     "eyes darting right quickly",
#     "eyes closing slowly in contentment",
#     "eyes opening wide alert",
#     "eyes narrowing slightly, watching",
#     "skirt fabric swaying gently",
#     "skirt shifting with movement",
#     "dress fabric settling, folds changing",
#     "skirt flaring slightly as she turns",
#     "fabric draping, natural folds",
#     "skirt lifting slightly, movement",
#     "hem swaying, graceful",
#     "fabric rippling with breeze",
#     "skirt smoothing down",
#     "dress adjusting, elegant",
#     "deep breath in, chest rising, eyes soft",
#     "breath holding, serene",
#     "breath out, shoulders dropping, relaxed",
#     "calm breathing, natural rhythm",
#     "sighing gently, content",
#     "inhaling slowly, standing taller",
#     "exhaling, relaxing shoulders",
#     "normal breathing, peaceful expression",
#     "deep breath, looking up",
#     "releasing breath, smiling softly",
# ]
# for i in range(170):
#     action = micro_actions[i % len(micro_actions)]
#     variation = [
#         "subtle", "gentle", "slight", "soft", "delicate",
#         "natural", "graceful", "quiet", "slow", "fluid",
#     ][i % 10]
#     FRAMES.append((f"micro_{i:03d}", f"{variation} {action}"))

# 测试用 LIMIT：环境变量 LIMIT=3 只跑前3帧
LIMIT = os.environ.get("LIMIT", "")
if LIMIT:
    FRAMES = FRAMES[:int(LIMIT)]

print(f"总帧数: {len(FRAMES)}")

# ============ ComfyUI API 提交（img2img 模式）============
def build_prompt(action, seed):
    """构建 img2img workflow: LoadImage -> VAEEncode -> KSampler(denoise=0.35)"""
    return {
        "3": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": STEPS, "cfg": CFG,
            "sampler_name": "euler_ancestral", "scheduler": "normal",
            "denoise": DENOISE,
            "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["11", 0]
        }},
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MODEL}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": f"{POS_BASE}, {action}", "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["4", 1]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "cybergf_frame", "images": ["8", 0]}},
        # img2img 输入
        "10": {"class_type": "LoadImage", "inputs": {"image": BASE_IMG_NAME}},
        "11": {"class_type": "VAEEncode", "inputs": {"pixels": ["10", 0], "vae": ["4", 2]}},
    }

def submit(prompt_data):
    req = urllib.request.Request(f"{COMFY_URL}/prompt",
        data=json.dumps({"prompt": prompt_data}).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req).read())
    return resp["prompt_id"]

def wait_done(prompt_id, timeout=1800):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            hist = json.loads(urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}").read())
            if prompt_id in hist:
                entry = hist[prompt_id]
                status = entry.get("status", {})
                if status.get("completed") and status.get("status_str") == "success":
                    return entry
                # error / interrupted -> return immediately so we can cancel and move on
                return {"error": status.get("status_str", "unknown"), "raw": entry}
        except:
            pass
        time.sleep(3)
    return None

def cancel_pending():
    """超时后中断 ComfyUI 当前任务并清空队列，避免积压"""
    try:
        urllib.request.urlopen(urllib.request.Request(f"{COMFY_URL}/interrupt", data=b"{}", headers={"Content-Type":"application/json"}), timeout=5).read()
    except: pass
    try:
        q = json.loads(urllib.request.urlopen(f"{COMFY_URL}/queue", timeout=5).read())
        ids = [item[1] for item in q.get("queue_pending", [])]
        if ids:
            body = json.dumps({"delete": ids}).encode()
            urllib.request.urlopen(urllib.request.Request(f"{COMFY_URL}/queue", data=body, headers={"Content-Type":"application/json"}), timeout=5).read()
    except: pass

def download_image(out_path):
    """从 ComfyUI output 拷贝最新的 cybergf_frame 图，白底转透明，缩放"""
    files = sorted([f for f in os.listdir(COMFY_OUTPUT_DIR) if f.startswith("cybergf_frame") and f.endswith(".png")])
    if not files:
        return False
    src = os.path.join(COMFY_OUTPUT_DIR, files[-1])
    img = Image.open(src).convert("RGBA")
    # 白底转透明
    data = img.getdata()
    new_data = []
    for item in data:
        if item[0] > 240 and item[1] > 240 and item[2] > 240:
            new_data.append((255, 255, 255, 0))
        else:
            new_data.append(item)
    img.putdata(new_data)
    # 缩放到 675x1200
    img = img.resize((675, 1200), Image.LANCZOS)
    img.save(out_path)
    # 删掉 ComfyUI output 里的临时文件，避免下次取错
    os.remove(src)
    return True

def ensure_ref_image():
    """确保基准图在 ComfyUI input 目录"""
    dst = os.path.join(COMFY_INPUT_DIR, BASE_IMG_NAME)
    if not os.path.exists(dst):
        shutil.copy(BASE_IMG, dst)
        print(f"已拷贝基准图到 ComfyUI input: {dst}")
    return dst

# ============ 主流程 ============
if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    ensure_ref_image()

    # 过滤已完成的
    todo = [(name, action) for name, action in FRAMES if not os.path.exists(os.path.join(OUT_DIR, f"{name}.png"))]
    print(f"总帧数: {len(FRAMES)}, 已完成: {len(FRAMES)-len(todo)}, 待生成: {len(todo)}")

    if not todo:
        print("全部已完成！")
    else:
        for idx, (name, action) in enumerate(todo):
            t0 = time.time()
            # 每帧 seed = 42 + frame_index（在完整 FRAMES 列表中的原始序号）
            frame_index_in_frames = next(i for i, (n, _) in enumerate(FRAMES) if n == name)
            seed = 42 + frame_index_in_frames
            print(f"[{idx+1}/{len(todo)}] {name} (seed={seed}): {action[:50]}...", flush=True)

            try:
                prompt = build_prompt(action, seed)
                print(f"  POS: {prompt['6']['inputs']['text']}", flush=True)
                print(f"  NEG: {prompt['7']['inputs']['text']}", flush=True)
                pid = submit(prompt)
                result = wait_done(pid)

                if result and "error" not in result:
                    out_path = os.path.join(OUT_DIR, f"{name}.png")
                    ok = download_image(out_path)
                    elapsed = time.time() - t0
                    if ok:
                        print(f"  OK ({elapsed:.1f}s)", flush=True)
                    else:
                        print(f"  下载失败 ({elapsed:.1f}s)", flush=True)
                        cancel_pending()
                        time.sleep(5)
                elif result and "error" in result:
                    elapsed = time.time() - t0
                    print(f"  COMFYUI_ERROR: {result['error']} ({elapsed:.1f}s) - cancelling", flush=True)
                    cancel_pending()
                    time.sleep(10)
                else:
                    print(f"  TIMEOUT/FAIL ({time.time()-t0:.1f}s) - cancelling queue", flush=True)
                    cancel_pending()
                    time.sleep(5)
            except Exception as e:
                print(f"  ERROR: {e}", flush=True)

    # 写 manifest.json
    manifest = {
        "version": 4,
        "frameW": 675,
        "frameH": 1200,
        "totalFrames": len([f for f in os.listdir(OUT_DIR) if f.endswith('.png')]),
        "base": "idle_000.png",
        "idleLoop": [f"idle_{i:03d}.png" for i in range(100)],
        "blinkSequence": [f"blink_{i:03d}.png" for i in range(20)],
        "mouthSequence": [f"mouth_{i:03d}.png" for i in range(50)],
        "expressions": {
            "happy": [f"happy_{i:03d}.png" for i in range(20)],
            "surprised": [f"surprised_{i:03d}.png" for i in range(20)],
            "thinking": [f"thinking_{i:03d}.png" for i in range(20)],
            "shy": [f"shy_{i:03d}.png" for i in range(20)],
            "angry": [f"angry_{i:03d}.png" for i in range(20)],
            "sad": [f"sad_{i:03d}.png" for i in range(20)],
            "sleepy": [f"sleepy_{i:03d}.png" for i in range(20)],
            "playful": [f"playful_{i:03d}.png" for i in range(20)],
        },
        "headTurn": [f"turn_{i:03d}.png" for i in range(100)],
    }
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"\n=== 批次完成 ===")
    print(f"输出目录: {OUT_DIR}")
    png_count = len([f for f in os.listdir(OUT_DIR) if f.endswith('.png')])
    print(f"PNG 帧数: {png_count} / 目标 {len(FRAMES)}")
