# app/services/llm_client.py
"""LLM 客户端：封装对 OpenAI 兼容 /chat/completions 接口的异步调用。"""

import asyncio
import logging

import httpx
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = logging.getLogger(__name__)

# 定义“可重试”的网络瞬时异常：
# - TimeoutException：连接/读/写/连接池超时（ConnectTimeout、ReadTimeout 等）
# - NetworkError：网络层错误（ConnectError、ReadError、WriteError 等）
# - RemoteProtocolError：对端中断连接、协议异常
# - asyncio.TimeoutError：上层 asyncio.wait_for 触发的超时
# 注意：4xx/5xx 产生的 httpx.HTTPStatusError 不在此列，所以不会被重试。
RETRYABLE_EXCEPTIONS = (
    httpx.TimeoutException,
    httpx.NetworkError,
    httpx.RemoteProtocolError,
    asyncio.TimeoutError,
)


class LLMClient:
    """异步 LLM 客户端。

    特性：
    - 进程内只维护一个 httpx.AsyncClient 连接池
    - 用 asyncio.Semaphore 限制同时进行的请求数
    - 对网络瞬时错误做指数退避重试；4xx 业务错误不重试
    """

    def __init__(self, max_concurrency: int = 5, timeout: float = 60.0):
        # 规范化 base_url，确保以 "/" 结尾，便于后续用相对路径 "chat/completions" 拼接
        base_url = settings.base_url.rstrip("/") + "/"

        # ★ 只创建这一个 AsyncClient，复用连接池；后续所有请求都走它
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {settings.api_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

        # 并发信号量：控制同时进行的请求数量，默认 5
        self._semaphore = asyncio.Semaphore(max_concurrency)

    @retry(
        # 最多尝试 3 次（含首次）
        stop=stop_after_attempt(3),
        # 指数退避：1s、2s、4s...（attempt_number-1 为指数，multiplier=1），单次等待上限 10s
        wait=wait_exponential(multiplier=1, min=1, max=10),
        # 只对上面定义的网络瞬时异常重试；HTTPStatusError 不会触发重试
        retry=retry_if_exception_type(RETRYABLE_EXCEPTIONS),
        # 重试前打告警日志，方便排查
        before_sleep=before_sleep_log(logger, logging.WARNING),
        # 重试耗尽后抛出原始异常，而不是 tenacity 的 RetryError
        reraise=True,
    )
    async def call(self, prompt: str) -> str:
        """对外入口：带重试；每次重试重新拿闸门钥匙，退避不占并发名额。"""
        return await self._post(prompt)

    async def _post(self, prompt: str) -> str:
        """单次实际请求：闸门只包住这一段，退出即还钥匙。"""
        async with self._semaphore:
            # POST 到 {base_url}chat/completions（OpenAI 兼容接口）
            response = await self._client.post(
                "chat/completions",
                json={
                    "model": settings.model,
                    # OpenAI Chat 消息格式
                    "messages": [
                        {"role": "user", "content": prompt},
                    ],
                },
            )

            # 非 2xx 抛 httpx.HTTPStatusError；
            # 它不在 RETRYABLE_EXCEPTIONS 中 → 400/401 会立刻失败、不重试
            response.raise_for_status()

            # 解析 JSON 并按 OpenAI 返回结构取回答文本
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def aclose(self) -> None:
        """关闭底层连接池，应用关闭时调用。"""
        await self._client.aclose()

    # 支持 async with LLMClient() as client
    async def __aenter__(self) -> "LLMClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()