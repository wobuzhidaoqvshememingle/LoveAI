# -*- coding: utf-8 -*-
"""R6 registry 收口验证。"""
import sys
sys.path.insert(0, "gateway")
from app.providers.registry import (
    FREE_PROVIDER_CATALOG, catalog_to_provider_config, zero_config_entries,
)

names = ["free_llm_com", "ovhcloud_anon", "nvidia_build"]
for n in names:
    e = [x for x in FREE_PROVIDER_CATALOG if x["name"] == n][0]
    pc = catalog_to_provider_config(e)
    print(f"{n}: enabled_by_default={e['enabled_by_default']} "
          f"priority={e['priority']} verified={e.get('verified_status')} "
          f"-> ProviderConfig.enabled={pc.enabled} priority={pc.priority}")
    assert e["enabled_by_default"] is False, n + " must be disabled"
    assert pc.enabled is False, n + " catalog_to_provider_config must yield enabled=False"

zc = [x["name"] for x in zero_config_entries()]
print("zero_config top6 =", zc[:6])
assert zc[:3] == ["llm7", "pollinations", "ollama"], zc[:3]
for n in names:
    assert n not in zc[:6], n + " must not crowd top"

# 确认可达的 verified_ok 仍默认启用未被误关
for reachable in ["llm7", "pollinations"]:
    e = [x for x in FREE_PROVIDER_CATALOG if x["name"] == reachable][0]
    assert e["enabled_by_default"] is True, reachable + " should stay enabled"
print("reachable verified_ok (llm7/pollinations) still enabled=True")
print("R6 REGISTRY ASSERT OK")
