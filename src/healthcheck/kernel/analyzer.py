"""Analyze collected data with the LLM through Semantic Kernel."""

from __future__ import annotations

from datetime import datetime
from importlib import resources

from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
from semantic_kernel.contents import ChatHistory

from healthcheck.collectors.base import CollectionResult
from healthcheck.config import LLMConfig
from healthcheck.kernel.factory import build_chat_service
from healthcheck.report.builder import format_for_llm

#: Mapping of language codes to full names used in prompts.
LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "tr": "Turkish",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "ru": "Russian",
    "ar": "Arabic",
    "zh": "Chinese",
}


def language_name(code: str) -> str:
    """Return the full language name for a code, defaulting to the code itself."""
    return LANGUAGE_NAMES.get(code.lower(), code)


def _load_prompt(name: str) -> str:
    return resources.files("healthcheck.kernel.prompts").joinpath(name).read_text(encoding="utf-8")


async def _complete(cfg: LLMConfig, system_prompt: str | None, user_prompt: str) -> str:
    """Run a single chat completion against the local LLM."""
    service = build_chat_service(cfg)
    history = ChatHistory()
    if system_prompt:
        history.add_system_message(system_prompt)
    history.add_user_message(user_prompt)
    settings = OpenAIChatPromptExecutionSettings(
        temperature=cfg.temperature,
        max_tokens=cfg.max_tokens,
    )
    response = await service.get_chat_message_content(chat_history=history, settings=settings)
    if response is None:
        raise RuntimeError("Received an empty response from the LLM.")
    return str(response)


async def analyze(
    cfg: LLMConfig,
    target_description: str,
    results: list[CollectionResult],
    timestamp: datetime | None = None,
) -> str:
    """Send collected data to the LLM and return the Markdown analysis (English)."""
    ts = timestamp or datetime.now()
    system_prompt = _load_prompt("system_prompt.txt")
    # De-duplicate while preserving collection order.
    categories: list[str] = []
    for res in results:
        if res.category not in categories:
            categories.append(res.category)
    category_list = "\n".join(f"- {c}" for c in categories)
    report_prompt = _load_prompt("report_prompt.txt").format(
        target=target_description,
        timestamp=ts.strftime("%Y-%m-%d %H:%M:%S"),
        categories=category_list,
        data=format_for_llm(results),
    )
    return await _complete(cfg, system_prompt, report_prompt)


async def translate(cfg: LLMConfig, markdown: str, target_lang: str) -> str:
    """Translate a Markdown report into the target language using the LLM."""
    prompt = _load_prompt("translate_prompt.txt").format(
        language=language_name(target_lang),
        content=markdown,
    )
    return await _complete(cfg, None, prompt)
