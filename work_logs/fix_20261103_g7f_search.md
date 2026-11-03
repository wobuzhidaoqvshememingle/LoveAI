# G7f-3 免费搜索换国内源实测（cn.bing.com）

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03
背景：G7e 测 DDG/Wikipedia 超时（本机直连国外不通）。本轮改走国内可达端点实测。

---

## 换的端点
**`https://cn.bing.com/search?q=…`**（Bing 国内版，requests 直连、无 key）。
备选实测：baidu 200 但反爬仅 1.5KB 壳页不可解析；sogou 200 但页面结构杂。最终选 cn.bing.com（返回完整结果页 HTML，可解析 `li.b_algo` 标题/链接/摘要）。

## 真实请求结果（通）

连通性探测：
```
bing_cn (200, 84067)   baidu (200, 1488[反爬壳页])   sogou (200, 466538)
```

端到端真实搜索（query「恋爱中男生主动报备行程说明什么」）：
```powershell
.\.venv\Scripts\python.exe work_logs\_g7f_e2e.py
```
真实输出片段：
```
=== 1) bing_cn 直连真搜 ===
结果条数: 8
 - 恋爱（一个人在生命历程中能够自主、自愿、自由建立的一种…）
   url: https://baike.baidu.com/item/%E6%81%8B%E7%88%B1/2234571
   snip: 恋爱是一种复杂的人类情感现象，涉及生物学、心理学和社会学…
 - 怎么样正确谈恋爱（恋爱人士必读） - 知乎
   url: https://zhuanlan.zhihu.com/p/375195299
   snip: 很多人觉得谈恋爱就是寻找对的人…
=== 2) WebSearchService 链路 used_web: True  web条数: 8
=== 3) 落库 source=web_search 行数: 8
```
即：自驱触发链 `retrieve_or_autofill` 真实走通（`used_web=True`），8 条真实公开结果并入并落库。

落库行（source=web_search，importance=0.5，source_ref=真实URL）：
- 列 `source='web_search'` 8 行；`source_ref` = bing 结果 URL（如 baike.baidu.com/item/恋爱…、zhuanlan.zhihu.com/p/375195299）。

## 改动
**文件**：`services/web_search_service.py`
- 新增 `bing_cn_search(query)`：requests 直连 cn.bing.com，正则解析 `li.b_algo` 标题/链接/摘要。
- `default_free_ai_searcher()` 改为**先 bing_cn 直连**，失败再退 BrowserAIHub(playwright)；两路全挂抛异常降级，不伪造。

## 备份 / SHA256
- 备份：`services/web_search_service.py.bak_20261103_g7f_search`
- 改前 PRE：`079268A30491BA06FB726866E2B7D00EB05A7681707AA630C0ADE57DDA8FB641`
- 改后 POST：`F37273A82EC1ED3331624CF6F3C2015169678849891DCC34DAC14E3637A422A5`
- `py_compile` 通过；回归 `pytest tests/test_free_model_router.py` → **30 passed**。

## 结论
国内 Bing 通、真实搜索结果拿到、自驱链 `used_web=True`、落库 `source=web_search` 8 行，全部为真实数据，未伪造。

本 fix log：`work_logs/fix_20261103_g7f_search.md`。
