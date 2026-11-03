# -*- coding: utf-8 -*-
"""G7e-12 诚实实跑：翻开关，真实 query 走 WebSearchService 三路检索。"""
import sys, json
sys.path.insert(0, ".")
from services.web_search_service import WebSearchService

QUERY = "恋爱中男生主动报备行程说明什么"

svc = WebSearchService(config={
    "web.autofill.enabled": True,
    "web.autofill.threshold": 2,
    "web.timeout": 15,
})
out = svc.answer_with_sources(QUERY)
print("=== used_web ===", out.get("used_web"))
print("=== degraded ===", out.get("degraded"))
print("=== sources ===", out.get("sources"))
print("=== reasons/outcome ===")
oc = svc.retrieve_or_autofill(QUERY)
print(json.dumps(oc.as_dict(), ensure_ascii=False, indent=2)[:2000])
print("=== answer head ===")
print((out.get("answer") or "")[:600])
