# -*- coding: utf-8 -*-
"""
Provider 注册中心 + 免费厂商目录。

- BUILDERS: ProviderConfig.type -> Provider 类 的映射。
  90% 厂商都是 OpenAI 兼容协议, 统一走 OpenAICompatibleProvider;
  只有 anthropic / gemini / ssh / huggingchat 单独写。
- build_provider(config): 根据 config.type 实例化对应 provider。
- FREE_PROVIDER_CATALOG: 50 家免费/本地/试用厂商元数据, 用于:
    1. 用户只贴 Key 时, key_detect 匹配后据此生成 ProviderConfig;
    2. Web UI 渲染"一键添加厂商"列表, 按"零配置 / 注册即送"分组;
    3. 零配置 provider priority 小, 排前面。

Dashboard 分组:
  🔥 零配置免费 (开箱即用)  -> is_zero_config=True
  🔑 注册即送 (点链接拿 Key) -> is_zero_config=False
"""
from __future__ import annotations

from typing import Type

from app.config import ProviderConfig
from app.providers.base import BaseProvider
from app.providers.anthropic import AnthropicProvider
from app.providers.gemini import GeminiProvider
from app.providers.huggingchat import HuggingChatProvider
from app.providers.openai_compat import OpenAICompatibleProvider
from app.providers.ssh_chat import SSHChatProvider
from app.providers.web_to_api import HuggingChatWebProvider, WebToApiProvider
from app.providers.cherry_studio import CherryStudioProvider
from app.providers.colibri import ColibriProvider  # 第三批：本地 MoE（Colibri 推理引擎）
from app.providers.dsh_free import DshFreeProvider  # G7e-10：DSH 本地免费池（默认关+隐私门）


# --------------------------------------------------------------------------- #
# type -> 类
# --------------------------------------------------------------------------- #
# 所有 OpenAI 兼容的 type 别名都映射到同一个通用类。
_OAI_COMPAT_ALIASES = {
    "openai_compatible",
    "openai",
    "openai_compat",
    "cloudflare",
    "cohere",
    "mistral",
    "ollama",
    "lm_studio",
    "lmstudio",
    "groq",
    "xai",
    "deepseek",
    "openrouter",
    "siliconflow",
    "zhipu",
    "dashscope",
    "tencent_hunyuan",
    "moonshot",
    "nvidia",
    "cerebras",
    "sambanova",
    "huggingface",
    "github_models",
    "together",
    "fireworks",
    "perplexity",
    "hyperbolic",
    "novita",
    "lepton",
    "featherless",
    "chutes",
    "pollinations",
    "zai",
    "wenxin",
    "minimax",
    "free_llm",
    "ovhcloud",
    "aitoken",
    "blockrun",
    "hermes",
    "freellm",
    "hetzner",
    "ascend",
    "monkeycode",
    "dots_studio",
    "libreclaude",
    "gemini_web2api",
}

BUILDERS: dict[str, Type[BaseProvider]] = {
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "ssh": SSHChatProvider,
    "huggingchat": HuggingChatProvider,
    # 网页转 API (Playwright 自动化, 慢, 路由时排候选后面)
    "web": WebToApiProvider,
    "web_huggingchat": HuggingChatWebProvider,
    # 浏览器本地跑 (WebLLM/WebGPU, 网关侧只能开网页, 不能直接 HTTP 调用)
    "browser": WebToApiProvider,
    # 桌面端 RPA (Windows, 模拟操作本机桌面软件)
    "desktop_cherry": CherryStudioProvider,
    # 本地 MoE 推理（Colibri 引擎，第三批落库；内存≥16GB+开关+服务探活才可用）
    "colibri": ColibriProvider,
    # DSH 本地免费池（127.0.0.1:18899；默认 disabled + 恋爱/隐私分级门，
    # 需 config.extra.enabled=true 或 DSH_FREE_ENABLED=1 才放行。G7e-10：原未登记进
    # BUILDERS，build_provider(type="dsh_free") 会 fallback 成 OpenAICompatibleProvider、
    # 丢掉隐私门；现显式路由到 DshFreeProvider。）
    "dsh_free": DshFreeProvider,
}
for _alias in _OAI_COMPAT_ALIASES:
    BUILDERS[_alias] = OpenAICompatibleProvider


def build_provider(config: ProviderConfig) -> BaseProvider:
    """根据 config.type 选类实例化。未知 type 默认走 OpenAI 兼容 (90% 厂商)。"""
    cls = BUILDERS.get(config.type)
    if cls is None:
        cls = OpenAICompatibleProvider
    return cls(config)


# --------------------------------------------------------------------------- #
# 免费厂商目录
# --------------------------------------------------------------------------- #
# 字段说明:
#   name              provider 唯一标识 (同时作为默认 config.name)
#   type              对应 ProviderConfig.type
#   default_base_url  默认 base_url; 留空字符串 = needs_verify, 用户自填
#   default_models    推荐模型名列表 (非穷举)
#   docs_url          官方文档/控制台
#   signup_url        注册/拿 Key 的页面
#   free_tier_note    免费额度说明
#   is_zero_config    是否无需注册无需 Key 即可用
#   needs_verify      端点/模型名用户需自行确认 (社区项目/实验性)
#   enabled_by_default 默认是否在配置里启用 (unsupported 类=False)
#   priority          默认优先级, 数字越小越高; 零配置组=1~15
FREE_PROVIDER_CATALOG: list[dict] = [
    # ======================================================================= #
    # 🔥 组 1: 零配置免费 (开箱即用, 不用 Key 不用注册)
    # ======================================================================= #
    {
        "name": "huggingface_ssh",
        "type": "ssh",
        "default_base_url": "ssh chat.hf.co",
        "default_models": ["qwen3-27b", "qwen3-72b"],
        "docs_url": "https://huggingface.co/chat",
        "signup_url": "https://huggingface.co/chat",
        "free_tier_note": "零配置免费，无需注册无需 Key，SSH 直连 (experimental)",
        "is_zero_config": True,
        "needs_verify": False,
        # R5(W6-3) 口径收口（原"待统一"）：
        #   ssh_chat 是 best-effort 占位——health_check 跑 `ssh ... exit`，
        #   非交互模式下 chat.hf.co 返回 rc=255（2026-10-10 实测不可达，见
        #   services/hf_ssh_channel.py disabled 占位）。网关启动自动注册只挑
        #   verified_ok（gateway/app/main.py），本条目实为 needs_ssh 本就不会被
        #   自动路由；但若被 Web UI/admin 经 catalog_to_provider_config 实例化，
        #   旧值 enabled_by_default=True + priority=1 会让不可达端点抢占所有可达
        #   端点。故：默认禁用 + priority 沉底（80，与其它 disabled 占位同档），
        #   用户确需可在后台手动开启。
        "enabled_by_default": False,
        "priority": 80,
        "cost_tier": "free",
    },
    {
        "name": "free_llm_com",
        "type": "openai_compatible",
        "default_base_url": "https://free-llm.com/v1",
        "default_models": ["deepseek-r1", "qwen2.5-72b", "llama-3.3-70b", "gemini-2.0-flash-lite"],
        "docs_url": "https://free-llm.com",
        "signup_url": "https://free-llm.com",
        "free_tier_note": "无注册 30 RPM，注册后更高；社区项目端点可能变",
        "is_zero_config": True,
        "needs_verify": True,
        # R6(W6-3) 口径收口：实测 verified_bad（2026-10-10 chat 404/403，端点已变更），
        # 不可达不得默认启用；priority 由 2 沉底到 81（原与 llm7 同档 2，会抢占可达端点）。
        "enabled_by_default": False,
        "priority": 81,
        "cost_tier": "free",
    },
    {
        "name": "ovhcloud_anon",
        "type": "openai_compatible",
        "default_base_url": "https://oa2eu-de.cloud.ovh.net/v1",
        "default_models": ["qwen3-coder-480b", "mistral-large-2", "llama-3.3-70b", "deepseek-r1-distill"],
        "docs_url": "https://endpoints.ai.cloud.ovh.net",
        "signup_url": "https://endpoints.ai.cloud.ovh.net",
        "free_tier_note": "匿名层 2 RPM，注册后提升",
        "is_zero_config": True,
        "needs_verify": False,
        # R6(W6-3) 口径收口：实测 verified_bad（2026-10-10 DNS 解析失败，旧端点失效；
        # 新端点 ovhcloud_kepler 实测 403 需鉴权），不可达不得默认启用；priority 由 3 沉底到 82。
        "enabled_by_default": False,
        "priority": 82,
        "cost_tier": "free",
    },
    {
        "name": "huggingchat",
        "type": "huggingchat",
        "default_base_url": "https://huggingface.co",
        "default_models": ["meta-llama/Llama-3.3-70B-Instruct", "mistralai/Mistral-Large-2", "Qwen/Qwen2.5-72B-Instruct"],
        "docs_url": "https://huggingface.co/chat",
        "signup_url": "https://huggingface.co/chat",
        "free_tier_note": "网页端免费，匿名会话有频率限制；best-effort",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 4,
        "cost_tier": "free",
    },
    {
        "name": "llm7",
        "type": "openai_compatible",
        "default_base_url": "https://api.llm7.io/v1",
        "default_models": ["DeepSeek-V4-Flash-0731", "gpt-4o-mini", "claude-3-5-sonnet", "llama-3.3-70b"],
        "docs_url": "https://llm7.io",
        "signup_url": "https://llm7.io",
        "free_tier_note": "50+ 模型, 基础速率免注册, 实测 200",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 2,
        "cost_tier": "free",
    },
    {
        "name": "pollinations",
        "type": "openai_compatible",
        "default_base_url": "https://text.pollinations.ai/openai",
        "default_models": ["openai-fast", "openai", "llama", "mistral"],
        "docs_url": "https://pollinations.ai",
        "signup_url": "https://pollinations.ai",
        "free_tier_note": "完全免费, 无需 Key, 实测 200",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 3,
        "cost_tier": "free",
    },
    {
        "name": "ollama",
        "type": "ollama",
        "default_base_url": "http://127.0.0.1:11434/v1",
        "default_models": ["loveai-qwen05b:latest", "loveai-qwen15b:latest"],
        "docs_url": "https://github.com/ollama/ollama/blob/main/docs/openai.md",
        "signup_url": "https://ollama.com/download",
        "free_tier_note": "本地跑模型, 完全免费; api_key 任意填",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 6,
        "cost_tier": "free",
    },
    {
        "name": "lm_studio",
        "type": "lm_studio",
        "default_base_url": "http://127.0.0.1:1234/v1",
        "default_models": ["local-model"],
        "docs_url": "https://lmstudio.ai/docs/api/openai-api",
        "signup_url": "https://lmstudio.ai",
        "free_tier_note": "本地跑模型, 完全免费; api_key 任意填",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 7,
        "cost_tier": "free",
    },
    {
        "name": "libreclaude",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["claude-3-haiku", "claude-3-5-sonnet"],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "社区免费 Claude 代理，端点不稳定，需用户自行确认",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 8,
        "cost_tier": "free",
    },
    {
        "name": "hermes_opencode",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["hermes-2-pro", "hermes-3-70b"],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "7 个模型公共池，适合上下文压缩/标题生成/摘要等辅助任务；端点需用户确认",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 9,
        "cost_tier": "free",
    },
    {
        "name": "aitoken_sbs",
        "type": "openai_compatible",
        "default_base_url": "https://aitoken.sbs/v1",
        "default_models": ["deepseek-chat", "qwen-plus", "glm-4-flash"],
        "docs_url": "https://aitoken.sbs",
        "signup_url": "https://aitoken.sbs",
        "free_tier_note": "浏览器直接用，写周报/审合同/做PPT/文案；社区项目端点可能变",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": True,
        "transport": "web",
        "priority": 10,
        "cost_tier": "free",
    },
    {
        "name": "freellm_pkg",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["gpt-4.1-nano", "deepseek-chat", "gemini-flash-lite", "claude-3-haiku"],
        "docs_url": "https://pypi.org/project/freellm",
        "signup_url": "",
        "free_tier_note": "pip install freellm 后直接调；网关里按 OpenAI 兼容端点接入，base_url 需用户确认",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 11,
        "cost_tier": "free",
    },
    {
        "name": "blockrun",
        "type": "openai_compatible",
        "default_base_url": "https://blockrun.ai/api/v1",
        "default_models": ["openai/gpt-6-astra", "deepseek-r1", "llama-3.3-70b", "qwen3-235b"],
        "docs_url": "https://blockrun.ai",
        "signup_url": "https://blockrun.ai",
        "free_tier_note": "115+ 模型, 但实测 chat 需 x402 USDC 加密支付, 非真免费",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": False,
        "priority": 80,
        "cost_tier": "high",
    },
    {
        "name": "nvidia_build",
        "type": "openai_compatible",
        "default_base_url": "https://ai.api.nvidia.com/v1",
        "default_models": ["qwen2.5-72b", "deepseek-v3", "llama-3.3-70b"],
        "docs_url": "https://build.nvidia.com",
        "signup_url": "https://build.nvidia.com",
        "free_tier_note": "聚合多个国产开源大模型，免费额度大方；端点需用户确认",
        "is_zero_config": True,
        "needs_verify": True,
        # R6(W6-3) 口径收口：实测 verified_bad（2026-10-10 404，build.nvidia.com 需 API Key），
        # 不可达不得默认启用；priority 由 13 沉底到 83。
        "enabled_by_default": False,
        "priority": 83,
        "cost_tier": "free",
    },
    {
        "name": "hetzner_experimental",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "Hetzner 实验性 API (EU 节点德国/芬兰)，慷慨速率限制，无计费系统，可能随时下线",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 14,
        "cost_tier": "free",
    },

    # -- 网页端 (transport=web, 网页转 API, 选择器 TODO) ------------------- #
    {
        "name": "notrack_ai",
        "type": "web",
        "default_base_url": "https://notrack.ai",
        "default_models": [],
        "docs_url": "https://notrack.ai",
        "signup_url": "https://notrack.ai",
        "free_tier_note": "免费私密无审查，无账号无追踪",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 15,
        "cost_tier": "free",
    },
    {
        "name": "plai_chat",
        "type": "web",
        "default_base_url": "https://plai.chat",
        "default_models": ["gpt-4o", "claude-3-5-sonnet", "gemini-2.0-flash", "llama-3.3-70b", "deepseek-r1"],
        "docs_url": "https://plai.chat",
        "signup_url": "https://plai.chat",
        "free_tier_note": "300+ 模型免费层不登录",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 16,
        "cost_tier": "free",
    },
    {
        "name": "glm_ai_chat",
        "type": "web",
        "default_base_url": "https://glm-ai.chat",
        "default_models": ["glm-4.7", "glm-4.7-flash"],
        "docs_url": "https://glm-ai.chat",
        "signup_url": "https://glm-ai.chat",
        "free_tier_note": "非官方免费 GLM，旗舰每天 40 条，GLM-4.7-Flash 无限",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 17,
        "cost_tier": "free",
    },
    {
        "name": "ptero",
        "type": "web",
        "default_base_url": "https://ptero.chat",
        "default_models": [],
        "docs_url": "https://ptero.chat",
        "signup_url": "https://ptero.chat",
        "free_tier_note": "开源多模型聊天，隐私优先，对话存本地浏览器",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 18,
        "cost_tier": "free",
    },
    {
        "name": "chatmoe",
        "type": "web",
        "default_base_url": "https://chatmoe.ai",
        "default_models": [],
        "docs_url": "https://chatmoe.ai",
        "signup_url": "https://chatmoe.ai",
        "free_tier_note": "免注册打开即用，联网搜索/文件分析/代码/网站部署",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 19,
        "cost_tier": "free",
    },
    {
        "name": "duck_ai",
        "type": "web",
        "default_base_url": "https://duck.ai",
        "default_models": ["gpt-4o-mini", "claude-3-haiku", "llama-3.3-70b"],
        "docs_url": "https://duck.ai",
        "signup_url": "https://duck.ai",
        "free_tier_note": "私密匿名，GPT-4o mini/Claude/Llama",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "chatgot",
        "type": "web",
        "default_base_url": "https://chatgot.io",
        "default_models": ["gpt-4o", "claude-3-5-sonnet", "gemini-2.0-flash", "deepseek-r1", "llama-3.3-70b"],
        "docs_url": "https://chatgot.io",
        "signup_url": "https://chatgot.io",
        "free_tier_note": "每天 10 次免费，GPT-4o/Claude/Gemini/DeepSeek/Llama",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 21,
        "cost_tier": "free",
    },
    {
        "name": "freegpt_tech",
        "type": "web",
        "default_base_url": "https://freegpt.tech",
        "default_models": ["gpt-4o"],
        "docs_url": "https://freegpt.tech",
        "signup_url": "https://freegpt.tech",
        "free_tier_note": "免费 GPT 无需登录，稳定 4 年",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 22,
        "cost_tier": "free",
    },
    {
        "name": "ddg_ai_chat",
        "type": "web",
        "default_base_url": "https://duckduckgo.com/?q=DuckDuckGo+AI+Chat",
        "default_models": ["llama-3.3-70b", "claude-3-haiku", "gpt-4o-mini", "o4-mini"],
        "docs_url": "https://duckduckgo.com/aichat",
        "signup_url": "https://duckduckgo.com/aichat",
        "free_tier_note": "DuckDuckGo AI Chat，不用账号，多个开源模型",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 23,
        "cost_tier": "free",
    },
    {
        "name": "perplexity_guest",
        "type": "web",
        "default_base_url": "https://www.perplexity.ai",
        "default_models": ["pplx-online"],
        "docs_url": "https://www.perplexity.ai/hub/faq",
        "signup_url": "https://www.perplexity.ai",
        "free_tier_note": "Perplexity Guest Mode 游客模式带搜索",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "web",
        "priority": 24,
        "cost_tier": "free",
    },

    # -- 浏览器本地跑 (transport=browser, WebLLM/WebGPU 完全离线) ---------- #
    {
        "name": "zalt_me",
        "type": "browser",
        "default_base_url": "https://zalt.me",
        "default_models": ["webllm-135m", "webllm-1b", "webllm-3b", "webllm-8b"],
        "docs_url": "https://zalt.me",
        "signup_url": "https://zalt.me",
        "free_tier_note": "WebLLM 浏览器跑 14 模型 (135M-8B)，WebGPU 加速，完全离线",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "browser",
        "priority": 25,
        "cost_tier": "free",
    },
    {
        "name": "local_ai_chat_inventivehq",
        "type": "browser",
        "default_base_url": "https://chat.inventivehq.com",
        "default_models": ["llama-3.2-1b", "llama-3.2-3b", "qwen-2.5-1.5b"],
        "docs_url": "https://chat.inventivehq.com",
        "signup_url": "https://chat.inventivehq.com",
        "free_tier_note": "浏览器本地 Llama 3.2 / Qwen 2.5，完全离线不用 Key",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "transport": "browser",
        "priority": 26,
        "cost_tier": "free",
    },

    # ======================================================================= #
    # 🔑 组 2: 注册即送 (点链接拿 Key, 低门槛免费层)
    # ======================================================================= #
    {
        "name": "gemini",
        "type": "gemini",
        "default_base_url": "https://generativelanguage.googleapis.com",
        "default_models": ["gemini-2.0-flash", "gemini-2.5-pro", "gemini-1.5-flash"],
        "docs_url": "https://ai.google.dev/gemini-api/docs",
        "signup_url": "https://aistudio.google.com/app/apikey",
        "free_tier_note": "免费层 RPM/RPD 有限, Flash 系列足够日常用",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "groq",
        "type": "openai_compatible",
        "default_base_url": "https://api.groq.com/openai/v1",
        "default_models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "deepseek-r1-distill-llama-70b"],
        "docs_url": "https://console.groq.com/docs",
        "signup_url": "https://console.groq.com/keys",
        "free_tier_note": "极速推理, 免费层 RPM 较高",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "cerebras",
        "type": "openai_compatible",
        "default_base_url": "https://api.cerebras.ai/v1",
        "default_models": ["llama-3.3-70b", "llama3.1-8b", "qwen-3-32b"],
        "docs_url": "https://docs.cerebras.ai",
        "signup_url": "https://cloud.cerebras.ai",
        "free_tier_note": "免费层有日额度, 速度极快",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "nvidia",
        "type": "openai_compatible",
        "default_base_url": "https://integrate.api.nvidia.com/v1",
        "default_models": ["meta/llama-3.3-70b-instruct", "nvidia/nemotron-4-340b-instruct", "qwen/qwen2.5-coder-32b-instruct"],
        "docs_url": "https://docs.api.nvidia.com",
        "signup_url": "https://build.nvidia.com",
        "free_tier_note": "NIM 免费层有 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "mistral",
        "type": "openai_compatible",
        "default_base_url": "https://api.mistral.ai/v1",
        "default_models": ["mistral-small-latest", "mistral-large-latest", "codestral-latest"],
        "docs_url": "https://docs.mistral.ai",
        "signup_url": "https://console.mistral.ai",
        "free_tier_note": "La Plateforme 免费试用 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "openrouter",
        "type": "openai_compatible",
        "default_base_url": "https://openrouter.ai/api/v1",
        "default_models": ["deepseek/deepseek-chat-v3-0324:free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen3-235b-a22b:free"],
        "docs_url": "https://openrouter.ai/docs",
        "signup_url": "https://openrouter.ai/keys",
        "free_tier_note": "聚合路由, 带 :free 后缀的模型免费",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "cohere",
        "type": "openai_compatible",
        "default_base_url": "https://api.cohere.ai/compose/v1",
        "default_models": ["command-r-plus", "command-r", "command-a-03-2025"],
        "docs_url": "https://docs.cohere.com",
        "signup_url": "https://dashboard.cohere.com/api-keys",
        "free_tier_note": "Trial key 免费 RPM",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "cloudflare",
        "type": "openai_compatible",
        "default_base_url": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1",
        "default_models": ["@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/qwen/qwen2.5-coder-32b-instruct", "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b"],
        "docs_url": "https://developers.cloudflare.com/workers-ai",
        "signup_url": "https://dash.cloudflare.com",
        "free_tier_note": "Workers AI 每日免费 tokens",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "zai",
        "type": "openai_compatible",
        "default_base_url": "https://api.z.ai/api/paas/v4",
        "default_models": ["glm-4.6", "glm-4.5-air", "glm-4.5-flash"],
        "docs_url": "https://docs.z.ai",
        "signup_url": "https://z.ai/manage-apikey",
        "free_tier_note": "z.ai GLM Coding Plan 有免费额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "huggingface",
        "type": "openai_compatible",
        "default_base_url": "https://api-inference.huggingface.co/v1",
        "default_models": ["meta-llama/Llama-3.3-70B-Instruct", "Qwen/Qwen2.5-72B-Instruct", "microsoft/Phi-3.5-mini-instruct"],
        "docs_url": "https://huggingface.co/docs/inference-endpoints",
        "signup_url": "https://huggingface.co/settings/tokens",
        "free_tier_note": "Inference API 免费层有速率限制",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "sambanova",
        "type": "openai_compatible",
        "default_base_url": "https://api.sambanova.ai/v1",
        "default_models": ["Meta-Llama-3.3-70B-Instruct", "Qwen2.5-72B-Instruct", "DeepSeek-R1-Distill-Llama-70B"],
        "docs_url": "https://docs.sambanova.ai",
        "signup_url": "https://cloud.sambanova.ai",
        "free_tier_note": "Developer 计划免费 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "github_models",
        "type": "openai_compatible",
        "default_base_url": "https://models.inference.ai.azure.com",
        "default_models": ["gpt-4o-mini", "OpenAI-gpt-4o", "Codestral-2501", "Llama-3.3-70B-Instruct"],
        "docs_url": "https://docs.github.com/en/github-models",
        "signup_url": "https://github.com/settings/tokens",
        "free_tier_note": "GitHub personal token, 免费 RPM 限次",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 20,
        "cost_tier": "free",
    },
    {
        "name": "siliconflow",
        "type": "openai_compatible",
        "default_base_url": "https://api.siliconflow.cn/v1",
        "default_models": ["Qwen/Qwen2.5-7B-Instruct", "deepseek-ai/DeepSeek-V3", "Pro/deepseek-ai/DeepSeek-R1"],
        "docs_url": "https://docs.siliconflow.cn",
        "signup_url": "https://cloud.siliconflow.cn/account/ak",
        "free_tier_note": "新用户送额度, 部分小模型免费",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "free",
    },
    {
        "name": "zhipu",
        "type": "openai_compatible",
        "default_base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_models": ["glm-4-flash", "glm-4-air", "glm-4-plus", "glm-4.5", "glm-4.7", "glm-5.3-flash"],
        "docs_url": "https://open.bigmodel.cn/dev/api",
        "signup_url": "https://open.bigmodel.cn/usercenter/apikeys",
        "free_tier_note": "glm-4-flash 永久免费",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "free",
    },
    {
        "name": "tencent_hunyuan",
        "type": "openai_compatible",
        "default_base_url": "https://api.hunyuan.cloud.tencent.com/v1",
        "default_models": ["hunyuan-turbos-latest", "hunyuan-lite", "hunyuan-pro"],
        "docs_url": "https://cloud.tencent.com/document/product/1729",
        "signup_url": "https://console.cloud.tencent.com/hunyuan/api-key",
        "free_tier_note": "hunyuan-lite 免费, 新用户送额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "free",
    },
    {
        "name": "wenxin",
        "type": "openai_compatible",
        "default_base_url": "https://qianfan.baidubce.com/v2",
        "default_models": ["ernie-4.5-turbo-128k", "ernie-speed-128k", "ernie-lite-8k"],
        "docs_url": "https://cloud.baidu.com/doc/WENXINWORKSHOP",
        "signup_url": "https://console.bce.baidu.com/qianfan/ais/console/applicationConsole/application",
        "free_tier_note": "ernie-speed / ernie-lite 免费额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "free",
    },
    {
        "name": "dashscope",
        "type": "openai_compatible",
        "default_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_models": ["qwen-turbo", "qwen-plus", "qwen-max", "qwen2.5-coder-32b-instruct"],
        "docs_url": "https://help.aliyun.com/zh/dashscope",
        "signup_url": "https://dashscope.console.aliyun.com/apiKey",
        "free_tier_note": "新用户送额度, qwen-turbo 有免费层",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "free",
    },
    {
        "name": "deepseek",
        "type": "openai_compatible",
        "default_base_url": "https://api.deepseek.com/v1",
        "default_models": ["deepseek-chat", "deepseek-reasoner"],
        "docs_url": "https://api-docs.deepseek.com",
        "signup_url": "https://platform.deepseek.com/api_keys",
        "free_tier_note": "注册送 500 万 token 额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "low",
    },
    {
        "name": "moonshot",
        "type": "openai_compatible",
        "default_base_url": "https://api.moonshot.cn/v1",
        "default_models": ["moonshot-v1-8k", "moonshot-v1-32k", "kimi-k2-0711-preview"],
        "docs_url": "https://platform.moonshot.cn/docs",
        "signup_url": "https://platform.moonshot.cn/console/api-keys",
        "free_tier_note": "新用户送免费 tokens",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 30,
        "cost_tier": "low",
    },
    {
        "name": "ascend",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["qwen3.5-72b", "qwen3.5-128b"],
        "docs_url": "https://www.huaweicloud.com/ascend/",
        "signup_url": "https://www.huaweicloud.com/ascend/",
        "free_tier_note": "华为昇腾模型服务，每日签到领免费额度；base_url 需用户确认",
        "is_zero_config": False,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 35,
        "cost_tier": "free",
    },
    {
        "name": "minimax",
        "type": "openai_compatible",
        "default_base_url": "https://api.minimax.chat/v1",
        "default_models": ["abab6.5s-chat", "abab7-chat-preview", "MiniMax-Text-01"],
        "docs_url": "https://platform.minimaxi.com/document/Models",
        "signup_url": "https://platform.minimaxi.com/",
        "free_tier_note": "实名送额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 35,
        "cost_tier": "low",
    },
    {
        "name": "monkeycode",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["gpt-5.4"],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "免费使用 GPT 5.4；端点需用户确认",
        "is_zero_config": False,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 35,
        "cost_tier": "free",
    },
    {
        "name": "dots_studio",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["dots-1.5-72b"],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "小红书开源多模态大模型，512K 上下文，MoE 280B/16B，预览期免费；端点需用户确认",
        "is_zero_config": False,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 35,
        "cost_tier": "free",
    },
    {
        "name": "xai",
        "type": "openai_compatible",
        "default_base_url": "https://api.x.ai/v1",
        "default_models": ["grok-2-latest", "grok-2-1212", "grok-beta"],
        "docs_url": "https://docs.x.ai",
        "signup_url": "https://console.x.ai",
        "free_tier_note": "注册送 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "together",
        "type": "openai_compatible",
        "default_base_url": "https://api.together.xyz/v1",
        "default_models": ["meta-llama/Llama-3.3-70B-Instruct-Turbo", "Qwen/Qwen2.5-72B-Instruct-Turbo", "deepseek-ai/DeepSeek-V3"],
        "docs_url": "https://docs.together.ai",
        "signup_url": "https://api.together.ai/settings/api-keys",
        "free_tier_note": "新用户 $1 免费额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "fireworks",
        "type": "openai_compatible",
        "default_base_url": "https://api.fireworks.ai/inference/v1",
        "default_models": ["accounts/fireworks/models/llama-v3p3-70b-instruct", "accounts/fireworks/models/qwen2p5-72b-instruct", "accounts/fireworks/models/deepseek-v3"],
        "docs_url": "https://docs.fireworks.ai",
        "signup_url": "https://fireworks.ai/account/api-keys",
        "free_tier_note": "注册送 $1 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "perplexity",
        "type": "openai_compatible",
        "default_base_url": "https://api.perplexity.ai",
        "default_models": ["sonar", "sonar-pro", "sonar-reasoning"],
        "docs_url": "https://docs.perplexity.ai",
        "signup_url": "https://www.perplexity.ai/settings/api",
        "free_tier_note": "按调用计费, 无永久免费层",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "hyperbolic",
        "type": "openai_compatible",
        "default_base_url": "https://api.hyperbolic.xyz/v1",
        "default_models": ["meta-llama/Meta-Llama-3.3-70B-Instruct", "Qwen/Qwen2.5-72B-Instruct", "deepseek-ai/DeepSeek-V3"],
        "docs_url": "https://docs.hyperbolic.xyz",
        "signup_url": "https://app.hyperbolic.xyz",
        "free_tier_note": "注册送 $1 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "novita",
        "type": "openai_compatible",
        "default_base_url": "https://api.novita.ai/v3/openai",
        "default_models": ["meta-llama/llama-3.3-70b-instruct", "qwen/qwen2.5-72b-instruct", "deepseek/deepseek-v3"],
        "docs_url": "https://docs.novita.ai",
        "signup_url": "https://novita.ai/settings/key-management",
        "free_tier_note": "新用户送 $0.5 额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "lepton",
        "type": "openai_compatible",
        "default_base_url": "https://api.lepton.ai/v1",
        "default_models": ["llama3.3-70b", "qwen2.5-72b", "mixtral-8x7b"],
        "docs_url": "https://www.lepton.ai/docs",
        "signup_url": "https://dashboard.lepton.ai",
        "free_tier_note": "注册送 credits",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "low",
    },
    {
        "name": "featherless",
        "type": "openai_compatible",
        "default_base_url": "https://api.featherless.ai/v1",
        "default_models": ["meta-llama/Llama-3.3-70B-Instruct", "Qwen/Qwen2.5-72B-Instruct"],
        "docs_url": "https://docs.featherless.ai",
        "signup_url": "https://featherless.ai",
        "free_tier_note": "聚合开源模型, 部分免费",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "free",
    },
    {
        "name": "chutes",
        "type": "openai_compatible",
        "default_base_url": "https://llm.chutes.ai/v1",
        "default_models": ["unsloth/Llama-3.3-70B-Instruct", "Qwen/Qwen2.5-72B-Instruct"],
        "docs_url": "https://chutes.ai",
        "signup_url": "https://chutes.ai",
        "free_tier_note": "去中心化 GPU, 注册送额度",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 40,
        "cost_tier": "free",
    },
    {
        "name": "openai",
        "type": "openai_compatible",
        "default_base_url": "https://api.openai.com/v1",
        "default_models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1", "o4-mini"],
        "docs_url": "https://platform.openai.com/docs",
        "signup_url": "https://platform.openai.com/api-keys",
        "free_tier_note": "付费, 无免费层 (新账号有时送额度)",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 50,
        "cost_tier": "high",
    },
    {
        "name": "anthropic",
        "type": "anthropic",
        "default_base_url": "https://api.anthropic.com",
        "default_models": ["claude-sonnet-4-5", "claude-opus-4-5", "claude-3-5-haiku-20241022"],
        "docs_url": "https://docs.anthropic.com",
        "signup_url": "https://console.anthropic.com/settings/keys",
        "free_tier_note": "付费, 无永久免费层",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": True,
        "priority": 50,
        "cost_tier": "high",
    },

    # ======================================================================= #
    # ⚠️ 组 3: 特殊/不支持/实验性 (默认不启用)
    # ======================================================================= #
    {
        "name": "dsh_our_free_model",
        "type": "unsupported",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "https://marketplace.visualstudio.com/items?itemName=dsh.dsh",
        "free_tier_note": "VS Code 插件，非 HTTP API，无法接入网关。用户可在 VS Code 里装 dsh 插件使用。",
        "is_zero_config": True,
        "needs_verify": False,
        "enabled_by_default": False,
        "priority": 90,
        "cost_tier": "free",
    },
    {
        "name": "gemini_web2api",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": ["gemini-2.0-flash", "gemini-1.5-pro"],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "非官方反代，需 Google 账号 cookie，ToS 风险自担；base_url 需用户自行部署",
        "is_zero_config": False,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 95,
        "cost_tier": "low",
    },
    {
        "name": "openai_compat_generic",
        "type": "openai_compatible",
        "default_base_url": "http://localhost:8000/v1",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "通用 OpenAI 兼容端点, 用户自填 base_url / Key / 模型",
        "is_zero_config": False,
        "needs_verify": False,
        "enabled_by_default": False,
        "priority": 99,
        "cost_tier": "low",
    },

    # ======================================================================= #
    # 2026-10-10 补充: 社区新发现的零配置/低门槛 provider
    # ======================================================================= #
    {
        "name": "keyless_ai",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "KeylessAI 聚合, 实测 ConnectTimeout, 待验证",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 27,
        "cost_tier": "free",
    },
    {
        "name": "ai_tools_api",
        "type": "openai_compatible",
        "default_base_url": "https://platform.aitools.cfd/v1",
        "default_models": [],
        "docs_url": "https://platform.aitools.cfd",
        "signup_url": "https://platform.aitools.cfd",
        "free_tier_note": "实测服务器通但 /v1/models 返回 404, 路径待确认",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 28,
        "cost_tier": "free",
    },
    {
        "name": "kilo_code_gateway",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "Kilo Code 文档称不用 Key, base_url 待确认",
        "is_zero_config": True,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 29,
        "cost_tier": "free",
    },
    {
        "name": "sharellm",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "注册后给免费路由, 120 请求/5 小时; 需注册",
        "is_zero_config": False,
        "needs_verify": True,
        "enabled_by_default": False,
        "priority": 60,
        "cost_tier": "free",
    },

    # ======================================================================= #
    # 2026-10-10 第三批: 匿名层/低门槛免费端点 (用户实测列表)
    # ======================================================================= #
    # --- 匿名层 (零配置, 基础速率, 部分实测 401 则需 Key) ---
    {
        "name": "ovhcloud_kepler",
        "type": "openai_compatible",
        "default_base_url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "default_models": ["qwen3-coder-480b", "llama-3.3-70b"],
        "docs_url": "https://endpoints.ai.cloud.ovh.net",
        "signup_url": "https://endpoints.ai.cloud.ovh.net",
        "free_tier_note": "OVHcloud Kepler 匿名层 2 RPM; 实测 /models 403 需鉴权(2026-10-13), 已改注册即送组",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 68, "cost_tier": "free",
    },
    {
        "name": "gonka_broker",
        "type": "openai_compatible",
        "default_base_url": "https://proxy.gonkabroker.com/v1",
        "default_models": [],
        "docs_url": "", "signup_url": "",
        "free_tier_note": "1M tokens/月免费; 实测 /models 200 但 chat 401 需 Key(2026-10-13), 已改注册即送组",
        "default_models": ["zai-org/GLM-5.3-Flash", "MiniMaxAI/MiniMax-M2.7", "deepseek-ai/DeepSeek-V4-Flash-0731"],
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 60, "cost_tier": "free",
    },
    {
        "name": "bazaarlink",
        "type": "openai_compatible",
        "default_base_url": "https://bazaarlink.ai/api/v1",
        "default_models": [],
        "docs_url": "https://bazaarlink.ai", "signup_url": "https://bazaarlink.ai",
        "free_tier_note": "每日免费额度; 实测 /models 401 需 Key(2026-10-13), 已改注册即送组",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 61, "cost_tier": "free",
    },
    {
        "name": "fastrouter",
        "type": "openai_compatible",
        "default_base_url": "https://api.fastrouter.ai/api/v1",
        "default_models": [],
        "docs_url": "https://fastrouter.ai", "signup_url": "https://fastrouter.ai",
        "free_tier_note": ":free 路由; 实测 /models 200 但 chat 403(2026-10-13), 已改注册即送组",
        "default_models": ["fastrouter/auto", "openai/gpt-6.1-sol", "anthropic/claude-sonnet-5.5"],
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 62, "cost_tier": "free",
    },
    {
        "name": "nagaai",
        "type": "openai_compatible",
        "default_base_url": "https://api.naga.ac/v1",
        "default_models": [],
        "docs_url": "https://naga.ac", "signup_url": "https://naga.ac",
        "free_tier_note": "零价格 chat 路由; 实测 /models 401 需 Key(2026-10-13), 已改注册即送组",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 63, "cost_tier": "free",
    },
    {
        "name": "poixe",
        "type": "openai_compatible",
        "default_base_url": "https://api.poixe.com/v1",
        "default_models": [],
        "docs_url": "https://poixe.com", "signup_url": "https://poixe.com",
        "free_tier_note": "每日重置免费额度; /models 200 无 Key, 已补真实模型名(2026-10-13), 待复测",
        "default_models": ["kimi-k3", "kimi-k2.6", "gpt-4.1-2025-04-14"],
        "is_zero_config": True, "needs_verify": True, "enabled_by_default": False,
        "priority": 20, "cost_tier": "free",
    },
    {
        "name": "electronhub",
        "type": "openai_compatible",
        "default_base_url": "https://api.electronhub.ai/v1",
        "default_models": [],
        "docs_url": "https://electronhub.ai", "signup_url": "https://electronhub.ai",
        "free_tier_note": "25 个 :free 路由; 实测 chat 401 需 Key(2026-10-13), 已改注册即送组",
        "default_models": ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 64, "cost_tier": "free",
    },
    {
        "name": "freeinference",
        "type": "openai_compatible",
        "default_base_url": "https://freeinference.org/v1",
        "default_models": [],
        "docs_url": "https://freeinference.org", "signup_url": "https://freeinference.org",
        "free_tier_note": "研究社区免费服务; 实测 chat 401 需 Key(2026-10-13), 已改注册即送组",
        "default_models": ["glm-5.3-flash", "minimax-m3", "qwen3.6-35b"],
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 65, "cost_tier": "free",
    },
    {
        "name": "meganova",
        "type": "openai_compatible",
        "default_base_url": "https://inference.meganova.ai/v1",
        "default_models": [],
        "docs_url": "https://meganova.ai", "signup_url": "https://meganova.ai",
        "free_tier_note": "tier-1 模型每日限制; /models 200 无 Key, 已补真实模型名(2026-10-13), 待复测",
        "default_models": ["meganova-ai/manta-mini-1.0", "meganova-ai/manta-flash-1.0", "Qwen/Qwen3-235B-A22B-Instruct-2507"],
        "is_zero_config": True, "needs_verify": True, "enabled_by_default": False,
        "priority": 23, "cost_tier": "free",
    },
    {
        "name": "helixmind",
        "type": "openai_compatible",
        "default_base_url": "https://helixmind.online/v1",
        "default_models": [],
        "docs_url": "https://helixmind.online", "signup_url": "https://helixmind.online",
        "free_tier_note": "3 RPM / 50 RPD; /models 200 无 Key, 已补真实模型名(2026-10-13), 待复测",
        "default_models": ["qwen3.8-max", "qwen3.8-27b", "deepseek-v4-flash-0731"],
        "is_zero_config": True, "needs_verify": True, "enabled_by_default": False,
        "priority": 24, "cost_tier": "free",
    },
    {
        "name": "vercel_ai_gateway",
        "type": "openai_compatible",
        "default_base_url": "https://ai-gateway.vercel.sh/v1",
        "default_models": [],
        "docs_url": "https://vercel.com/ai/gateway", "signup_url": "https://vercel.com/ai/gateway",
        "free_tier_note": "$5/月免费 credits; 实测 /models 401 需 Key(2026-10-13), 已改注册即送组",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 66, "cost_tier": "free",
    },
    {
        "name": "mnnai",
        "type": "openai_compatible",
        "default_base_url": "https://api.mnnai.ru/v1",
        "default_models": [],
        "docs_url": "https://mnnai.ru", "signup_url": "https://mnnai.ru",
        "free_tier_note": "每月一次免费 credits; /models 200 无 Key, 已补真实模型名(2026-10-13), 待复测",
        "default_models": ["gpt-6.1-sol", "gpt-6-luna", "gpt-chat-latest"],
        "is_zero_config": True, "needs_verify": True, "enabled_by_default": False,
        "priority": 26, "cost_tier": "free",
    },
    {
        "name": "speka",
        "type": "openai_compatible",
        "default_base_url": "https://speka.me/v1",
        "default_models": [],
        "docs_url": "https://speka.me", "signup_url": "https://speka.me",
        "free_tier_note": "$1 模型使用/月; /models 200 无 Key, 已补真实模型名(2026-10-13), 待复测",
        "default_models": ["deepseek-ai/deepseek-v4-flash", "nvidia/nemotron-3-nano-30b-a3b", "meta/llama-3.3-70b-instruct"],
        "is_zero_config": True, "needs_verify": True, "enabled_by_default": False,
        "priority": 27, "cost_tier": "free",
    },
    {
        "name": "airforce",
        "type": "openai_compatible",
        "default_base_url": "https://api.airforce/v1",
        "default_models": [],
        "docs_url": "https://airforce.ai", "signup_url": "https://airforce.ai",
        "free_tier_note": "实测 chat 402 需付费, 仅模型列表免费(2026-10-13), 已改注册即送组",
        "default_models": ["glm-5.3-flash", "qwen3.8-27b", "gpt-oss-120b"],
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 67, "cost_tier": "low",
    },

    # --- 注册就送 (需 Key) ---
    {
        "name": "modelscope",
        "type": "openai_compatible",
        "default_base_url": "https://api-inference.modelscope.cn/v1",
        "default_models": ["Qwen/Qwen2.5-72B-Instruct"],
        "docs_url": "https://modelscope.cn", "signup_url": "https://modelscope.cn",
        "free_tier_note": "阿里达摩院, 每天 2000 次",
        "is_zero_config": False, "needs_verify": False, "enabled_by_default": True,
        "priority": 41, "cost_tier": "free",
    },
    {
        "name": "voidai",
        "type": "openai_compatible",
        "default_base_url": "https://api.voidai.app/v1",
        "default_models": [],
        "docs_url": "https://voidai.app", "signup_url": "https://voidai.app",
        "free_tier_note": "125K credits/天, 实测服务器 500",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 42, "cost_tier": "free",
    },
    {
        "name": "ai21_labs",
        "type": "openai_compatible",
        "default_base_url": "https://api.ai21.com/studio/v1",
        "default_models": ["jamba-large", "j2-mid"],
        "docs_url": "https://docs.ai21.com", "signup_url": "https://studio.ai21.com",
        "free_tier_note": "开发者免费层",
        "is_zero_config": False, "needs_verify": False, "enabled_by_default": True,
        "priority": 43, "cost_tier": "low",
    },
    {
        "name": "aionlabs",
        "type": "openai_compatible",
        "default_base_url": "https://api.aionlabs.ai/v1",
        "default_models": [],
        "docs_url": "https://aionlabs.ai", "signup_url": "https://aionlabs.ai",
        "free_tier_note": "速率限制免费账户",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 44, "cost_tier": "free",
    },

    # ======================================================================= #
    # 2026-10-13 补充: 抖音借鉴（娄老师说的对 / AI替你干活：WorkBuddy 白嫖外部模型）
    # ======================================================================= #
    {
        "name": "agnes_ai",
        "type": "openai_compatible",
        "default_base_url": "",
        "default_models": [],
        "docs_url": "",
        "signup_url": "",
        "free_tier_note": "Agnes AI 2026 开放文本/图片/视频三类免费 API，OpenAI 兼容格式（抖音 WorkBuddy 白嫖演示来源）；视频 OCR 显示域名形如 apihub.agnes-ai*(后缀被截断)，base_url 未确认，需用户注册后自填",
        "is_zero_config": False, "needs_verify": True, "enabled_by_default": False,
        "priority": 45, "cost_tier": "free",
    },
]


def _infer_transport(entry: dict) -> str:
    """按 type 推断 transport: api / web / ssh / browser。catalog 里显式写了就用显式值。"""
    if entry.get("transport"):
        return entry["transport"]
    t = entry.get("type", "")
    if t == "ssh":
        return "ssh"
    if t == "browser":
        return "browser"
    if t.startswith("web") or t == "huggingchat":
        # huggingchat 的 web API 也归到 web 类 (慢, 候选排后)
        return "web"
    return "api"


# 归一化: 给每条 catalog 补 transport 字段 (dashboard 分组用)
for _e in FREE_PROVIDER_CATALOG:
    _e.setdefault("transport", _infer_transport(_e))


# --------------------------------------------------------------------------- #
# 实测可达性标注 (2026-10-10 实际 HTTP probe 结果, 不造假)
#   verified_ok    — GET {base_url}/models 返回 2xx, 开箱即用
#   verified_bad   — HTTP 实测失败 (404 / DNS / 连接拒绝), 标注原因
#   needs_local    — 需要本机跑服务 (Ollama/LM Studio), 不是网络问题
#   needs_ssh      — 需要 SSH 客户端 (chat.hf.co), 网关 best-effort
#   needs_browser  — 需要 Playwright 浏览器自动化, 未实测选择器
#   unverified     — 无 base_url 或社区项目, 用户自填自验
#   needs_key      — 注册即送组, 本来就要 Key (不是"跑不通")
# --------------------------------------------------------------------------- #
_PROBE_RESULTS: dict[str, dict] = {
    # 实测 chat 200 真出文本 (2026-10-10 端到端验证)
    "pollinations":       {"verified_status": "verified_ok",    "verified_note": "实测 chat 200, 返回 'Hey there, friend.', 完全免费无 Key"},
    "llm7":               {"verified_status": "verified_ok",    "verified_note": "实测 chat 200, DeepSeek-V4-Flash 真出文本, 50+ 模型基础速率免注册"},
    # /models 200 但 chat 要付费/401
    "blockrun":           {"verified_status": "verified_bad",   "verified_note": "/models 200 但 chat 402, 需 x402 USDC 加密支付, 非真免费"},
    "airforce":           {"verified_status": "verified_bad",   "verified_note": "实测 chat 402 需付费"},
    "voidai":             {"verified_status": "verified_bad",   "verified_note": "实测 500 服务器错误"},
    "kilo_code_gateway":  {"verified_status": "verified_bad",   "verified_note": "实测 401, 需 Key"},
    "gonka_broker":       {"verified_status": "verified_bad",   "verified_note": "实测 /models 200 但 chat 401 需 Key (2026-10-13)"},
    "bazaarlink":         {"verified_status": "verified_bad",   "verified_note": "实测 /models 401 需 Key (2026-10-13)"},
    "fastrouter":         {"verified_status": "verified_bad",   "verified_note": "实测 /models 200 但 chat 403 (2026-10-13)"},
    "nagaai":             {"verified_status": "verified_bad",   "verified_note": "实测 /models 401 需 Key (2026-10-13)"},
    "electronhub":        {"verified_status": "verified_bad",   "verified_note": "实测 chat 401 需 Key (2026-10-13)"},
    "freeinference":     {"verified_status": "verified_bad",   "verified_note": "实测 chat 401 需 Key (2026-10-13)"},
    # 实测失败
    "free_llm_com":      {"verified_status": "verified_bad",   "verified_note": "实测 404/403, 端点可能已变更"},
    "ovhcloud_anon":     {"verified_status": "verified_bad",   "verified_note": "实测 DNS 解析失败 (旧端点), 新端点 kepler 待实测"},
    "ovhcloud_kepler":    {"verified_status": "verified_bad",   "verified_note": "实测 /models 403 需鉴权 (2026-10-13)"},
    "nvidia_build":       {"verified_status": "verified_bad",   "verified_note": "实测 404, build.nvidia.com 需要 API Key"},
    "ddg_ai_chat":        {"verified_status": "verified_bad",   "verified_note": "实测 ConnectTimeout, DDG AI Chat 不开放 API"},
    "keyless_ai":         {"verified_status": "verified_bad",   "verified_note": "实测 ConnectTimeout, 服务不可达"},
    "ai_tools_api":       {"verified_status": "unverified",     "verified_note": "服务器通但 /v1/models 404, 路径待确认"},
    # 需要本地/SSH/浏览器
    "ollama":            {"verified_status": "needs_local",    "verified_note": "需本机安装 Ollama 并启动 (11434), 装好即通"},
    "lm_studio":         {"verified_status": "needs_local",    "verified_note": "需本机安装 LM Studio 并开启 Local Server (1234)"},
    "huggingface_ssh":   {"verified_status": "needs_ssh",      "verified_note": "需本机 ssh 客户端, 首次连接交互式确认 host key"},
    "huggingchat":       {"verified_status": "needs_browser",  "verified_note": "HF 网页匿名会话, web API best-effort, 频率限制严"},
}

# 把 transport=web/browser 的零配置条目统一标 needs_browser
for _e in FREE_PROVIDER_CATALOG:
    name = _e["name"]
    if name in _PROBE_RESULTS:
        _e.update(_PROBE_RESULTS[name])
    elif _e.get("is_zero_config"):
        if _e.get("transport") == "web":
            _e["verified_status"] = "needs_browser"
            _e["verified_note"] = "网页端服务, 需 Playwright 自动化; 未实测选择器, 可能因网页改版失效"
        elif _e.get("transport") == "browser":
            _e["verified_status"] = "needs_browser"
            _e["verified_note"] = "浏览器本地 WebLLM/WebGPU, 网关侧只能打开网页, 不能直接 HTTP 调用"
        elif not _e.get("default_base_url"):
            _e["verified_status"] = "unverified"
            _e["verified_note"] = "社区项目, base_url 未确认, 用户自行填入后实测"
        else:
            _e["verified_status"] = "unverified"
            _e["verified_note"] = "未实测, 用户启用后由路由层 health_check 验证"
    else:
        _e["verified_status"] = "needs_key"
        _e["verified_note"] = "注册即送, 需填 API Key"


def catalog_to_provider_config(entry: dict) -> ProviderConfig:
    """把 catalog 元数据转成 ProviderConfig (供自动配置/Web UI 用)。

    - enabled_by_default=False 的条目默认 disabled (用户手动开)。
    - type=unsupported 的不实例化 (调用方应跳过)。
    """
    if entry.get("type") == "unsupported":
        raise ValueError(f"{entry['name']} 是 unsupported 类型, 不能 build 成 provider")
    return ProviderConfig(
        name=entry["name"],
        type=entry["type"],
        base_url=entry.get("default_base_url", ""),
        models=list(entry.get("default_models", [])),
        priority=int(entry.get("priority", 100)),
        cost_tier=entry.get("cost_tier", "low"),
        enabled=bool(entry.get("enabled_by_default", True)),
        extra={},
    )


def zero_config_entries() -> list[dict]:
    """Dashboard 分组: 🔥 零配置免费。
    排序: verified_ok > needs_local/needs_ssh/needs_browser > unverified > verified_bad。
    真正能用的排最前, 跑不通的沉底。
    """
    _ORDER = {"verified_ok": 0, "needs_local": 1, "needs_ssh": 2, "needs_browser": 3,
              "unverified": 4, "verified_bad": 5}
    return sorted(
        [e for e in FREE_PROVIDER_CATALOG if e.get("is_zero_config") and e.get("type") != "unsupported"],
        key=lambda e: (_ORDER.get(e.get("verified_status", "unverified"), 9), e.get("priority", 999)),
    )


def signup_required_entries() -> list[dict]:
    """Dashboard 分组: 🔑 注册即送 (按 priority 升序)。"""
    return sorted(
        [e for e in FREE_PROVIDER_CATALOG if not e.get("is_zero_config")],
        key=lambda e: e.get("priority", 999),
    )
