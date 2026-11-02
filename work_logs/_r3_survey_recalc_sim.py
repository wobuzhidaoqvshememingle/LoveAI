# -*- coding: utf-8 -*-
# R3 survey script #3 - READ-ONLY simulation of recalculate_from_history for egg roll
# Replicates services/affection_engine.py:953-1088 EXACTLY, but does NOT write anything.
# Goal: predict what current_affection.total_score WOULD become if recalc were triggered.
import sqlite3, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from datetime import datetime

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"

# ---- constants copied verbatim from affection_engine.py ----
WEIGHTS = {
    "physical_attraction":2,"chat_resonance":11,"humor":2,"thoughtfulness":9,
    "trust":15,"respect":6,"common_interest":3,"emotional_value":8,"future_alignment":11,
    "family":2,"spending":2,"lifestyle":2,"independence":3,"security":8,
    "growth":3,"romance":3,"emotional_stability":6,"intimacy":11,
}
WEIGHT_SUM = sum(WEIGHTS.values())
RELATION_BONUS_TIERS=[(0,0.0),(30,2.0),(90,4.0),(180,6.0),(365,8.0)]

_KEYWORD_RULES = {
    "想你":{"intimacy":2.0,"emotional_value":1.5},"开心":{"emotional_value":1.5},
    "喜欢你":{"intimacy":2.0,"trust":1.5},"谢谢":{"respect":1.5,"emotional_value":1.0},
    "算了":{"emotional_value":-1.5,"security":-1.0},"随便":{"respect":-1.5,"emotional_value":-1.0},
    "不想聊":{"chat_resonance":-2.0,"emotional_value":-1.5},"别烦我":{"respect":-2.0,"security":-1.5},
    "我爱你":{"intimacy":3.0,"emotional_value":2.0,"romance":2.0},"爱你":{"intimacy":2.0,"emotional_value":1.5,"romance":1.5},
    "宝贝":{"intimacy":1.5,"romance":1.0},"老婆":{"intimacy":2.0,"romance":1.5,"future_alignment":1.0},
    "老公":{"intimacy":2.0,"romance":1.5,"future_alignment":1.0},"么么哒":{"intimacy":2.0,"romance":1.5},
    "晚安":{"emotional_value":1.0,"intimacy":0.5},"早安":{"emotional_value":1.0,"intimacy":0.5},
    "注意身体":{"emotional_value":2.0,"trust":1.5,"security":1.5},"别太累":{"emotional_value":2.0,"trust":1.5},
    "记得吃饭":{"emotional_value":2.0,"trust":1.5,"security":1.0},"点了外卖":{"emotional_value":3.0,"trust":2.0,"security":2.0},
    "给你点":{"emotional_value":2.5,"trust":2.0},"怎么了":{"emotional_value":1.5,"trust":1.0,"chat_resonance":1.0},
    "宝宝":{"intimacy":1.5,"emotional_value":1.0},"好呀":{"chat_resonance":1.5,"emotional_value":1.0},
    "一起":{"intimacy":1.5,"future_alignment":1.0},"约会":{"romance":2.0,"intimacy":1.5},
    "见面":{"intimacy":1.5,"romance":1.0},"不要脸":{"intimacy":1.0,"romance":0.5},
    "滚":{"intimacy":0.5},"打你":{"intimacy":1.0,"romance":0.5},"油嘴滑舌":{"intimacy":1.0,"romance":0.5},
    "嗯":{"chat_resonance":-0.5},"哦哦":{"chat_resonance":-0.5},"呵呵":{"respect":-1.0,"emotional_value":-1.0},
    "随便你":{"respect":-1.5,"emotional_value":-1.0},"关你什么事":{"respect":-2.0,"trust":-1.5},
    "别管我":{"security":-1.5,"trust":-1.0},
}
_INVESTMENT_KEYWORDS=["点了外卖","给你点","给你买","帮你","陪你","等你","接你","送你","给你做","记得吃饭","注意身体","别太累","早点睡","多喝水","穿多点","小心"]
_PROACTIVE_LOVE_KEYWORDS=["我爱你","爱你","想你","想你了","喜欢你","么么哒","宝贝","宝宝","晚安宝贝","早安"]

con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

# ---- replicate ----
messages = cur.execute(
    "SELECT direction, content, msg_type FROM chat_messages WHERE person_id=:pid ORDER BY id ASC",
    {"pid": PID}).fetchall()
print("messages loaded:", len(messages))

scores = {dim:50.0 for dim in WEIGHTS}
analysis = {"total_messages":len(messages),"sent_count":0,"received_count":0,
            "proactive_love":0,"investment_acts":0,"tsundere_moments":0,
            "conversation_starts":0,"perfunctory_count":0}
prev_direction=None
for i,msg in enumerate(messages):
    direction=msg["direction"]; content=(msg["content"] or ""); msg_type=(msg["msg_type"] or "text")
    if direction=="sent": analysis["sent_count"]+=1
    else: analysis["received_count"]+=1
    if direction=="received" and prev_direction!="received":
        if i==0 or messages[i-1]["direction"]=="sent":
            analysis["conversation_starts"]+=1
    if direction=="received":
        is_proactive=False
        if i>0 and messages[i-1]["direction"]=="sent":
            prev_content=(messages[i-1]["content"] or "")
            demand=["说爱我","想我吗","叫我","说想我","亲我"]
            if not any(p in prev_content for p in demand): is_proactive=True
        else:
            is_proactive=True
        if is_proactive:
            for kw in _PROACTIVE_LOVE_KEYWORDS:
                if kw in content:
                    analysis["proactive_love"]+=1
                    scores["intimacy"]=min(100,scores["intimacy"]+1.5)
                    scores["emotional_value"]=min(100,scores["emotional_value"]+1.0)
                    scores["romance"]=min(100,scores["romance"]+1.0)
                    break
    if direction=="received":
        for kw in _INVESTMENT_KEYWORDS:
            if kw in content:
                analysis["investment_acts"]+=1
                scores["trust"]=min(100,scores["trust"]+2.0)
                scores["security"]=min(100,scores["security"]+1.5)
                scores["emotional_value"]=min(100,scores["emotional_value"]+1.5)
                break
    if direction=="received":
        ts_words=["滚","不要脸","谁是你老婆","油嘴滑舌","打你"]
        if any(w in content for w in ts_words):
            is_ts=False
            if i+1<len(messages):
                nm=messages[i+1]; nc=(nm["content"] or "")
                if nm["direction"]=="received" or "表情" in nc or "哈哈" in nc:
                    is_ts=True
            if msg_type in ("image","animation","sticker") or "表情" in content:
                is_ts=True
            if len(content)<=10 and any(w in content for w in ["滚","不要脸","打你"]):
                is_ts=True
            if is_ts:
                analysis["tsundere_moments"]+=1
                scores["intimacy"]=min(100,scores["intimacy"]+1.0)
                scores["romance"]=min(100,scores["romance"]+0.5)
                scores["chat_resonance"]=min(100,scores["chat_resonance"]+0.5)
    if direction=="received" and len(content)<=3:
        if content in ("嗯","哦","哦哦","呵呵","。。。"):
            analysis["perfunctory_count"]+=1
            scores["chat_resonance"]=max(0,scores["chat_resonance"]-0.5)
    for kw,dims in _KEYWORD_RULES.items():
        if kw in content:
            for dim,delta in dims.items():
                factor=1.0 if direction=="received" else 0.3
                scores[dim]=max(0,min(100,scores[dim]+delta*factor))
    prev_direction=direction

total=len(messages)
if total>0:
    other_ratio=analysis["received_count"]/total
    if other_ratio>0.5:
        scores["emotional_value"]=min(100,scores["emotional_value"]+(other_ratio-0.5)*10)
        scores["intimacy"]=min(100,scores["intimacy"]+(other_ratio-0.5)*5)
    if analysis["conversation_starts"]>0:
        start_ratio=analysis["conversation_starts"]/max(1,total//5)
        scores["emotional_value"]=min(100,scores["emotional_value"]+min(5,start_ratio*3))
        scores["security"]=min(100,scores["security"]+min(3,start_ratio*2))
    if analysis["investment_acts"]>0:
        scores["trust"]=min(100,scores["trust"]+analysis["investment_acts"]*1.0)
        scores["future_alignment"]=min(100,scores["future_alignment"]+analysis["investment_acts"]*0.5)
    if analysis["tsundere_moments"]>0:
        scores["romance"]=min(100,scores["romance"]+analysis["tsundere_moments"]*0.8)
        scores["humor"]=min(100,scores["humor"]+analysis["tsundere_moments"]*0.5)

base=sum(scores[d]*WEIGHTS[d] for d in WEIGHTS)/WEIGHT_SUM
base=round(base,1)

# relation bonus
row=cur.execute("SELECT MIN(created_at) fa FROM chat_messages WHERE person_id=:p",{"p":PID}).fetchone()
first_at=row["fa"]
first_dt=datetime.strptime(first_at,"%Y-%m-%d %H:%M:%S") if first_at else None
days=(datetime.utcnow()-first_dt).days if first_dt else 0
bonus=0.0
for thr,b in RELATION_BONUS_TIERS:
    if days>=thr: bonus=b
health=50.0  # egg roll stored health=50.0 -> offset 0.0
health_offset=(health-50.0)/50.0*6.0
recalc_total=round(base+bonus+health_offset,1)

def stage_of(t):
    return 0 if t<10 else 1 if t<20 else 2 if t<30 else 3 if t<40 else 4 if t<50 else 5 if t<60 else 6 if t<70 else 7 if t<80 else 8 if t<90 else 9

print("\n--- analysis counters ---")
print(analysis)
print("\n--- recalc scores (18 dims) ---")
for d in WEIGHTS: print(f"  {d:22s} {scores[d]:.2f}")
print(f"\nfirst chat_messages created_at = {first_at}  days={days}")
print(f"weighted base = {base}")
print(f"relation bonus = {bonus}")
print(f"health offset  = {health_offset}")
print(f">>> RECALC total_score = {recalc_total}   stage={stage_of(recalc_total)}")
print(f">>> CURRENT stored total = 68.0   stage=6")
print(f">>> delta (recalc - current) = {round(recalc_total-68.0,1)}")

# validation: reproduce current stored scores total
stored=json.loads(cur.execute("SELECT scores_json FROM current_affection WHERE person_id=:p",{"p":PID}).fetchone()["scores_json"])
sb=sum(stored.get(d,50.0)*WEIGHTS[d] for d in WEIGHTS)/WEIGHT_SUM
print(f"\n[validate] stored-scores weighted base = {round(sb,1)} + bonus {bonus} = {round(sb+bonus,1)} (expect ~68.0)")
con.close()
print("\nDONE (read-only, no writes)")
