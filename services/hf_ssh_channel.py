"""
LoveAI v2 - R3.3-42 HuggingFace 公开 SSH 聊天通道（用户需求通道，当前未接线·待凭据）
====================================================================

状态说明（G7e 复查口径纠正 2026-11-03）
--------------------------------------
本模块 **不是死代码/历史实验残留**，是用户在需求文档里明确要的零配置免费通道
（见 ``docs/交接与需求/LoveAI需求日志_融会贯通版.md`` L8「SSH chat.hf.co 免 Key 通道 P1」、
R3.3-42 / R3.3-65「23 个零配置免费 provider 含 ssh chat.hf.co 免费 Qwen3.8-27B 零 Key」）。
它当前是「**探讨后的方案没被接线**」——卡在外部凭据，不是被废弃。

撤标理由（相对 G7d 误标的 @deprecated）：
  * 用户口径：「我们没有死代码，只有冲突代码和没有接线的代码」；本模块属后者。
  * 根因经 2026-10-17 复盘修正（``docs/免费AI通道全景清单-20261017.md`` §三）：
    exit=255 **不是**「无端点/DNS 不通」，而是 SSHD 正常应答后要求凭据：
    ``Permission denied (publickey,keyboard-interactive)``；
    ``Test-NetConnection chat.hf.co:22 -> TcpTestSucceeded=True``（端点存在、有应答）。
    即：**免费 ≠ 免凭据**，匿名登录被拒，故当前 disabled。
  * 因此保留 disabled 占位（fail-soft：未启用即 raise，不静默假答）是正确设计，
    不是「弃用」。

接线方案（待用户提供凭据后落地）：
  1. 用户持有可登录 chat.hf.co（或自备堡垒机）的 SSH publickey 凭据；
  2. ``pip install paramiko``；
  3. ``config.json`` 设 ``llm.free.hf_ssh.enabled=true`` 并填
     ``host/port/user/key_path/remote_model``；
  4. 把本模块 :meth:`HFSSHChannel.chat` 里「真启用分支」的 paramiko exec 骨架
     （当前为占位 raise）补成真实远端推理调用，并在 ``llm_gateway`` 降级链挂入。
在此之前本通道保持 disabled，不参与自动路由，不污染降级链。

设计目标
--------
原设想：通过 SSH 到 HuggingFace 公开端点（如 ``chat.hf.co`` / ``benchmark-hf.co``），
免 API Key 借宿公共沙箱里的 ``transformers`` / ``huggingface_hub`` 跑推理，
作为零配置兜底的第六通道。

实测结论（2026-10-10 首测 / 2026-10-17 复盘 / 2026-10-28 复核）
-------------------------------------------------------------
首测（2026-10-10 Windows PowerShell 本机）::

    ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o BatchMode=yes \
        whatever@chat.hf.co exit          # exit=255
    ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o BatchMode=yes \
        whatever@benchmark-hf.co exit     # exit=255

2026-10-17 复盘纠正根因：exit=255 的 stderr 是
``87433@chat.hf.co: Permission denied (publickey,keyboard-interactive)``，
``chat.hf.co:22`` TCP 连通、SSHD 有应答——**端点活着，只是拒绝匿名/无凭据登录**。
2026-10-28 复核：仍需凭据，保持 disabled 占位。

因此本模块按需求写成 **disabled 占位实现**：
    * 类 :class:`HFSSHChannel` 对外保留 ``chat()`` 接口；
    * ``chat()`` 在 disabled 状态下直接 :class:`HFSSHChannelDisabled`，不静默假答；
    * 在 ``llm_gateway`` 的降级链里把该层标为 ``disabled``，不参与自动轮询；
    * 若未来用户提供 publickey 凭据并装好 paramiko，填好 host/user/key_path 即可启用。

什么时候这个通道会真正启用？
----------------------------
1. 用户提供可登录 chat.hf.co 的 SSH publickey 凭据（或自备堡垒机 -> HF 容器）；
2. 跳板上跑着一个能执行 ``python -c "from transformers import ...; ..."`` 的沙箱；
3. 已安装 ``paramiko``（``pip install paramiko``）；
4. 在 ``config.json`` 里把 ``llm.free.hf_ssh.enabled`` 置 ``true``，并填：
   ``llm.free.hf_ssh.host`` / ``port`` / ``user`` / ``key_path`` / ``remote_model``。

在没有上述条件之前，本通道永远 disabled，不会污染降级链。
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


# 探测结果缓存：2026-10-10 实测两个域名均不通。
# 这是模块级常量，测试/UI 直接读它判断是否展示该通道。
SSH_PROBE_RESULTS: dict = {
    "chat.hf.co": {"reachable": False, "exit_code": 255,
                   "note": "ssh whatever@chat.hf.co exit -> 255 (连接被拒/DNS 不通)"},
    "benchmark-hf.co": {"reachable": False, "exit_code": 255,
                        "note": "ssh whatever@benchmark-hf.co exit -> 255 (连接被拒/DNS 不通)"},
}


class HFSSHChannelDisabled(RuntimeError):
    """HF SSH 通道当前被 disabled（未探测到公开端点 / 未配置跳板）。"""


class HFSSHChannel:
    """免 Key 的 HuggingFace SSH 聊天通道（当前 disabled 占位）。

    使用方式::

        ch = HFSSHChannel(config)
        try:
            text = ch.chat("你是助手", "你好")
        except HFSSHChannelDisabled as e:
            # 降级到下一层（ollama / free router / 规则模板）
            ...
    """

    #: 模块级总开关；False = 当前环境探测不到公开 SSH 端点，chat() 一律 raise。
    ENABLED: bool = False

    def __init__(self, config=None) -> None:
        self.config = config
        # 从 config 读用户是否强制开启（默认关）
        try:
            self._forced_on = bool(
                config and getattr(config, "get", None)
                and config.get("llm.free.hf_ssh.enabled", False)
            )
        except Exception:  # noqa: BLE001
            self._forced_on = False

        # 用户自配跳板时读这些字段；未配置即空
        self.host: str = ""
        self.port: int = 22
        self.user: str = ""
        self.key_path: str = ""
        self.remote_model: str = ""
        if self._forced_on:
            try:
                self.host = str(config.get("llm.free.hf_ssh.host", "") or "")
                self.port = int(config.get("llm.free.hf_ssh.port", 22) or 22)
                self.user = str(config.get("llm.free.hf_ssh.user", "") or "")
                self.key_path = str(config.get("llm.free.hf_ssh.key_path", "") or "")
                self.remote_model = str(
                    config.get("llm.free.hf_ssh.remote_model", "") or "")
            except Exception as e:  # noqa: BLE001
                logger.warning("读取 hf_ssh 配置异常，回退 disabled: %s", e)
                self._forced_on = False

    # ------------------------------------------------------------------ #
    # 状态查询
    # ------------------------------------------------------------------ #
    def is_enabled(self) -> bool:
        """通道是否启用。当前默认 False（公开端点未探测到）。"""
        if not self._forced_on:
            return False
        # 用户强制开启时，至少要配了 host/user 才算真启用
        return bool(self.host and self.user)

    def status(self) -> dict:
        """给 UI/设置页看的状态快照。"""
        return {
            "name": "huggingface_ssh",
            "enabled": self.is_enabled(),
            "disabled_reason": ("公开 SSH 端点 chat.hf.co/benchmark-hf.co "
                                "实测不可达（exit=255）；需用户自配跳板"),
            "probe": SSH_PROBE_RESULTS,
            "host": self.host,
            "port": self.port,
            "model": self.remote_model,
        }

    # ------------------------------------------------------------------ #
    # 聊天主入口
    # ------------------------------------------------------------------ #
    def chat(self, system_prompt: str, user_prompt: str,
             temperature: float = 0.7, max_tokens: int = 512) -> str:
        """通过 SSH 到远端 HF 沙箱跑 transformers 聊天。

        当前实现：disabled -> 直接 raise :class:`HFSSHChannelDisabled`，
        由调用方降级到下一层（ollama / free router / 规则模板）。

        未来启用条件见模块 docstring；启用后应使用 paramiko：
        ::

            import paramiko
            cli = paramiko.SSHClient()
            cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            cli.connect(self.host, port=self.port,
                        username=self.user, key_filename=self.key_path, timeout=10)
            stdin, stdout, stderr = cli.exec_command(remote_cmd)
        """
        if not self.is_enabled():
            raise HFSSHChannelDisabled(
                "HF SSH endpoint not reachable in current network "
                "(chat.hf.co / benchmark-hf.co exit=255); "
                "需用户在 config.llm.free.hf_ssh 自配跳板后再启用。")
        # 真启用分支（用户自配跳板）：预留 paramiko 调用骨架。
        # 当前没有可连的端点，故只做接口占位，不发真实请求。
        raise HFSSHChannelDisabled(
            "HF SSH channel enabled in config but paramiko/remote "
            "execution stub not yet wired; please report this if you "
            "have a working bastion.")


# ---------------------------------------------------------------------- #
# llm_gateway 降级链钩子：标记本通道在链中的状态
# ---------------------------------------------------------------------- #
def describe_for_chain() -> dict:
    """llm_gateway 用这个 dict 决定是否把 hf_ssh 挂进降级链。

    当前永远返回 ``enabled=False``，即「不挂进自动降级链」。
    未来用户配好跳板后，把 :data:`HFSSHChannel.ENABLED` 与 config 同时打开即可。
    """
    return {
        "layer": "hf_ssh",
        "enabled": False,
        "reason": "公开 SSH 端点实测不可达；待用户自配跳板后启用",
        "fallback_to": ["l2_ollama", "free_router", "rules_template"],
    }
