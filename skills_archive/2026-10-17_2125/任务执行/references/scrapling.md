---
name: 自适应爬虫
description: "Scrapling 自适应网页爬虫框架使用指南。当用户需要爬取网页数据、采集网站信息、抓取商品/文章/列表数据、绕过Cloudflare等反爬机制、处理JavaScript渲染的动态页面时使用。支持自适应元素重定位（网站改版不失效）、三种爬取模式（静态HTTP/隐身浏览器/动态渲染）、CSS和XPath选择器。触发场景：用户说'爬这个网站''采集数据''抓网页内容''这个网站有反爬怎么办''帮我把这个页面的数据弄下来'。"
---

# Scrapling 自适应爬虫

## 安装

```bash
# 基础安装（仅解析引擎）
pip install scrapling

# 完整安装（含爬取引擎、浏览器、AI集成）
pip install "scrapling[all]"
scrapling install  # 下载浏览器依赖
```

要求 Python 3.10+。

---

## 第一步：选 Fetcher 模式

根据目标网站类型选，选错会导致爬不到数据：

| 网站类型 | 用哪个 | 速度 | 说明 |
|---|---|---|---|
| 静态页面，内容直接在HTML里 | `Fetcher` | 最快 | 轻量HTTP请求，TLS指纹混淆 |
| 有反爬（Cloudflare、验证码、浏览器指纹检测） | `StealthyFetcher` | 中等 | 模拟真实浏览器，隐身模式 |
| SPA单页应用，内容靠JS加载 | `DynamicFetcher` | 最慢 | 自动渲染JS，等待页面加载完 |

**判断方法**：先用 `Fetcher` 试，拿到的HTML里没有目标数据 → 换 `DynamicFetcher`；如果被拦截/403/Cloudflare挑战 → 换 `StealthyFetcher`。

---

## 核心用法

### 1. 基础爬取（静态页面）

```python
from scrapling.fetchers import Fetcher

page = Fetcher.get('https://example.com')

# CSS选择器
titles = page.css('h2.title::text').getall()
links = page.css('a.link::attr(href)').getall()

# XPath选择器
prices = page.xpath('//span[@class="price"]/text()').getall()

# 取第一个
first_title = page.css('h2::text').get('')
```

### 2. 隐身模式（绕过反爬）

```python
from scrapling.fetchers import StealthyFetcher

# 自动绕过Cloudflare等反爬
page = StealthyFetcher.fetch('https://anti-bot-site.com', headless=True)
content = page.css('.main-content::text').get('')
```

### 3. 动态渲染（JS加载的页面）

```python
from scrapling.fetchers import DynamicFetcher

# 等待JS执行完再提取
page = DynamicFetcher.fetch('https://spa-app.com', wait_selector='.product-list')
products = page.css('.product')
```

---

## 自适应元素追踪（核心卖点）

网站改版后选择器失效是爬虫最大的维护成本。Scrapling 可以记住元素特征，改版后自动重定位：

```python
from scrapling.fetchers import Fetcher

page = Fetcher.get('https://shop.example.com/products')

# 第一次：保存元素指纹
products = page.css('.product-item', auto_save=True)

# 以后网站改版了：自动重定位，不用改选择器
products = page.css('.product-item', adaptive=True)
```

- `auto_save=True`：首次爬取时保存元素的标签、属性、结构、内容特征
- `adaptive=True`：网站改版后，通过相似度算法自动找到新位置

---

## 批量爬取模式

### 并发爬取（类Scrapy）

```python
from scrapling import Crawler

class MySpider(Crawler):
    start_urls = ['https://example.com/page/1', 'https://example.com/page/2']

    def parse(self, page):
        for item in page.css('.article'):
            yield {
                'title': item.css('h3::text').get(''),
                'url': item.css('a::attr(href)').get('')
            }

# 运行，10个并发
spider = MySpider(concurrent=10)
spider.crawl()
```

### 链接自动提取

```python
# 自动发现页面内的目标链接
links = page.extract_links(url_filter='/product/')
```

---

## 数据输出

```python
# 存JSON
page.save_as('data.json')

# 存CSV（配合提取的数据）
import csv
with open('output.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['title', 'price'])
    writer.writeheader()
    for product in products:
        writer.writerow({'title': product.css('.name::text').get(''),
                         'price': product.css('.price::text').get('')})
```

---

## 注意事项

1. **先看 robots.txt**：爬取前访问 `目标网站/robots.txt`，遵守规则
2. **控制频率**：不要高频请求，加延迟（`Fetcher.get(url, delay=2)`），避免IP被封
3. **自适应有误差**：关键数据要二次校验，`adaptive` 模式不是100%准确
4. **动态页面慢**：`DynamicFetcher` 和 `StealthyFetcher` 都会启动浏览器，比 `Fetcher` 慢很多，能用静态就不用动态
5. **代理**：大规模爬取建议配代理池，`Fetcher.get(url, proxy='http://ip:port')`

---

## 快速决策树

```
要爬数据
├─ 网站有Cloudflare/反爬？ → StealthyFetcher
├─ 内容是JS动态加载的？ → DynamicFetcher
└─ 普通静态页面 → Fetcher
    └─ 网站经常改版？ → 加 adaptive=True + auto_save=True
```
