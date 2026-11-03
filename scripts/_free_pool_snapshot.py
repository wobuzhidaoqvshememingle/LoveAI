# -*- coding: utf-8 -*-
"""免费合格池基线/复测脚本：与 llm_gateway.get_free_router() 同样方式构建
FreeModelRouter(config)，输出 routing_snapshot 的 channels（provider/model/eligible）。
不调用 probe_all（本环境无 openai SDK；_alive 留空=unknown，eligible 判据只排除
显式 dead/disabled/cooldown/限流，unknown 视为可入选）。liveness 由独立 stdlib 探测另证。
"""
import json, os, sys, time
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from services.config_service import ConfigService
from services.free_model_router import FreeModelRouter

cfg = ConfigService(os.path.join(ROOT, "config.json"))
router = FreeModelRouter(cfg)

snap = router.routing_snapshot()
channels = snap["channels"]

providers = {}
for c in channels:
    providers.setdefault(c["provider"], []).append(c)

print("=" * 60)
print(f"snapshot generated_at = {snap['generated_at']}  ({time.strftime('%H:%M:%S')})")
print(f"price_gate mode = {snap['mode']}")
print(f"总通道数(过价格门) = {len(channels)}")
print("=" * 60)
elig_channels = 0
elig_providers = set()
for prov, rows in sorted(providers.items()):
    e = [r for r in rows if r["eligible"]]
    elig_channels += len(e)
    if e:
        elig_providers.add(prov)
    print(f"\n[provider={prov}] 通道数={len(rows)} eligible通道={len(e)}")
    for r in rows:
        flag = "ELIG" if r["eligible"] else "----"
        print(f"   {flag} {r['model']:<45} score={r['effective_score']} cd_until={r['cooldown_until']} limit={r['limits'].get('rpm_used') is not None}")

print("\n" + "=" * 60)
print(f">>> eligible 通道数 = {elig_channels}")
print(f">>> eligible provider 数 = {len(elig_providers)} -> {sorted(elig_providers)}")
print("=" * 60)
