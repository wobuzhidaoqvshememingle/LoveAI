# MCP 工具配置手册

> 5款MCP工具的安装、配置与使用说明。通过MCP协议统一接入AI客户端。

---

## 1. apify-mcp-server（数据爬取引擎）

### 核心功能
通过MCP协议连接Apify平台，提供数千个现成爬虫（社媒、地图、电商等），支持一键抓取网页数据、搜索爬虫、获取爬虫详情。

### 安装配置

1. 注册Apify账号并获取API Token：
   - Apify Console → Settings → Integrations → API tokens

2. 配置MCP客户端（以Claude Desktop为例）：
```json
{
  "mcpServers": {
    "apify": {
      "command": "npx",
      "args": ["-y", "@apify/actors-mcp-server"],
      "env": {
        "APIFY_TOKEN": "你的Apify API Token"
      }
    }
  }
}
```

3. 重启客户端即可使用。

### 适用场景
- 需要现成爬虫（社媒/地图/电商等）
- 大规模数据爬取
- 不想自己写爬虫逻辑

---

## 2. page-agent（网页自然语言操控）

### 核心功能
纯前端JavaScript实现，无需后端/浏览器插件，通过自然语言指令操控网页DOM（点击、填表、导航等），支持自定义LLM。

### 安装配置

1. npm安装：
```bash
npm install page-agent
```

2. 初始化并连接自定义LLM：
```javascript
import { PageAgent } from 'page-agent'
const agent = new PageAgent({
  model: '你的模型名',
  baseURL: '你的模型API地址',
  apiKey: '你的API Key',
  language: 'zh-CN'
})
```

3. 执行指令：
```javascript
await agent.execute('点击登录按钮，输入用户名和密码并提交')
```

### 适用场景
- 在当前打开的网页内直接操作
- 不需要启动独立浏览器
- 轻量级页面交互

---

## 3. github-mcp-server（GitHub开发助手）

### 核心功能
GitHub官方MCP服务器，支持通过自然语言操作GitHub仓库（创建PR、管理Issue、查看代码、触发Actions等）。

### 安装配置

**方式一：VS Code一键安装**
- 打开命令面板 → 输入"GitHub MCP: Install Remote Server" → 完成OAuth授权

**方式二：手动配置（Claude Desktop为例）**
```json
{
  "mcpServers": {
    "github": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "-e", "GITHUB_PERSONAL_ACCESS_TOKEN", "ghcr.io/github/github-mcp-server"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "你的GitHub PAT"
      }
    }
  }
}
```

### 适用场景
- 代码仓库管理
- PR/Issue操作
- CI/CD触发

---

## 4. playwright-mcp（浏览器自动化核心）

### 核心功能
基于Playwright的MCP服务器，支持多浏览器（Chrome/Firefox/WebKit）自动化，提供70+工具（导航、点击、填表、截图、网络模拟等），通过无障碍快照实现精准交互。

### 安装配置

**标准配置（支持多数MCP客户端）：**
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

**VS Code安装：**
```bash
code --add-mcp '{"name":"playwright","command":"npx","args":["@playwright/mcp@latest"]}'
```

### 说明
- 首次使用会自动下载浏览器
- 支持 `--headless` 参数开启无头模式

### 适用场景
- 复杂浏览器自动化
- 多浏览器兼容测试
- 需要截图、网络模拟等高级功能

---

## 5. agent-browser（浏览器自动化CLI）

### 核心功能
面向AI Agent的浏览器自动化CLI，支持通过命令行操控浏览器（打开网页、点击元素、填表、截图等），提供AI友好的页面快照（带元素引用）。

### 安装配置

1. 安装CLI：
```bash
npm install -g agent-browser
# 或
brew install agent-browser
```

2. 下载专属Chrome：
```bash
agent-browser install
```

3. 注册为Claude Skill：
```bash
npx skills add vercel-labs/agent-browser
```

### 使用示例
```bash
agent-browser open https://example.com    # 打开网页
agent-browser snapshot -i                 # 获取页面元素快照
agent-browser click @e1                   # 点击快照中引用为@e1的元素
```

### 适用场景
- 命令行驱动的浏览器自动化
- AI Agent快速接入浏览器能力
- 轻量级页面交互任务

---

## 工具选择速查

| 需求 | 推荐工具 |
|------|----------|
| 现成爬虫、大规模数据 | Apify MCP |
| 自己写爬虫、绕过反爬、自适应改版 | Scrapling（见scrapling.md） |
| 页面内自然语言操控 | page-agent |
| 完整浏览器自动化、70+工具 | Playwright MCP |
| 命令行浏览器操控、AI Agent友好 | agent-browser CLI |
| GitHub仓库操作 | GitHub MCP |

---

## 注意事项

1. 所有工具均需遵循MCP协议，确保客户端支持MCP
2. 涉及API Token、PAT等敏感信息，需妥善保管，避免泄露
3. 浏览器自动化操作需遵守目标网站的robots协议和使用条款
4. 多个MCP工具可同时配置在同一个客户端中，按需调用
