"""Semantic Kernel and local LLM (LM Studio) service factory.

LM Studio exposes an OpenAI-compatible API, so we use the OpenAIChatCompletion
service with an AsyncOpenAI client whose base_url points at LM Studio.
"""

from __future__ import annotations

import httpx
from openai import AsyncOpenAI
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion

from healthcheck.config import LLMConfig

SERVICE_ID = "local-llm"


def _build_async_client(cfg: LLMConfig) -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url=cfg.base_url,
        api_key=cfg.api_key or "lm-studio",
        timeout=httpx.Timeout(cfg.request_timeout, connect=15.0),
        max_retries=1,
    )


def build_chat_service(cfg: LLMConfig) -> OpenAIChatCompletion:
    """Build a chat-completion service connected to LM Studio."""
    return OpenAIChatCompletion(
        ai_model_id=cfg.model_id,
        service_id=SERVICE_ID,
        async_client=_build_async_client(cfg),
    )


def build_kernel(cfg: LLMConfig) -> Kernel:
    """Build a Kernel with the local LLM service registered."""
    kernel = Kernel()
    kernel.add_service(build_chat_service(cfg))
    return kernel
