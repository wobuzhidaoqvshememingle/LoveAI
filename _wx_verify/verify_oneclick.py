# -*- coding: utf-8 -*-
"""通路2 验证：WechatOneClick 低风险闭环 discover->key->decrypt->read->run。
consent_high_risk=False；不触发注入；E盘原库只读；key 不明文打印。"""
import sys, os, traceback, json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

ACCT = "wxid_01ahr1ba97o722_90eb"

try:
    print("==[0] contract header (R1/R2/R3 from source) ==")
    src = open(os.path.join(ROOT, "services", "wechat_oneclick.py"), encoding="utf-8").read()
    head = src[:src.index("=====", src.index('"""') + 3)] if '"""' in src else ""
    for line in src.splitlines()[1:40]:
        if line.startswith(("R1", "R2", "R3", "R4")):
            print("  " + line.strip())

    from services.wechat_oneclick import WechatOneClick
    oc = WechatOneClick()
    print("instantiated WechatOneClick ok; work_root =", oc.WORK_ROOT if hasattr(oc, "WORK_ROOT") else "data/wechat_decrypted")

    print("==[1] discover() ==")
    d = oc.discover()
    print("ok =", d["ok"], "| total_db =", d["total_db"], "| roots =",
          [(r["path"], r["exists"], r["kind"]) for r in d["roots_scanned"]])
    for a in d["accounts"]:
        print(f"  account={a['account_id']} layout={a['layout']} version={a['version']}"
              f" family={a['version_family']} db_count={a['db_count']}"
              f" msg_db_count={a['message_db_count']} key_state={a['key_state']}"
              f" importable={a['importable']}")

    print("==[2] run(consent_high_risk=False, acquire_key_if_missing=False) ==")
    r = oc.run(account_ids=[ACCT], consent_high_risk=False)
    print("run ok =", r["ok"], "| total_messages =", r["total_messages"])
    for p in r["per_account"]:
        print(f"  per_account: {json.dumps(p, ensure_ascii=False)}")
    print("used =", r["used"])
    print("errors =", json.dumps(r["errors"], ensure_ascii=False))
    print("progress =", oc.get_progress())
    print("---- last_log (stage trail) ----")
    for line in oc.last_log():
        print("  " + line)
    print("==[DONE] ==")
except Exception:
    print("==[EXCEPTION] ==")
    traceback.print_exc()
    sys.exit(1)
