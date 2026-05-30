"""Format collected data for the LLM and assemble the final Markdown report."""

from __future__ import annotations

from datetime import datetime

from healthcheck.collectors.base import CollectionResult

#: Maximum characters per command output sent to the LLM (token budget).
MAX_OUTPUT_CHARS = 1800

#: Localized labels for report structure. Falls back to English for unknown languages.
LABELS: dict[str, dict[str, str]] = {
    "en": {
        "title": "Linux Assessment Report",
        "target": "Target",
        "generated": "Generated",
        "model": "Analysis model",
        "categories": "Collected categories",
        "appendix": "Appendix: Raw Collection Data",
        "category_error": "Category error",
        "no_output": "(no output)",
    },
    "tr": {
        "title": "Linux Degerlendirme Raporu",
        "target": "Hedef",
        "generated": "Olusturulma",
        "model": "Analiz modeli",
        "categories": "Toplanan kategori sayisi",
        "appendix": "Ek: Ham Toplama Verileri",
        "category_error": "Kategori hatasi",
        "no_output": "(cikti yok)",
    },
}


def _labels(lang: str) -> dict[str, str]:
    return LABELS.get(lang, LABELS["en"])


def _truncate(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncated, {len(text)} chars total]"


def format_for_llm(results: list[CollectionResult]) -> str:
    """Render collected data into a compact text block for the LLM (English)."""
    parts: list[str] = []
    for res in results:
        parts.append(f"\n### [{res.category}] {res.title}")
        if res.error:
            parts.append(f"(CATEGORY ERROR: {res.error})")
            continue
        for check in res.checks:
            status = "OK" if check.result.ok else f"ERROR(exit={check.result.exit_code})"
            parts.append(f"\n- {check.title}  [{status}]")
            parts.append(f"  $ {check.command}")
            body = check.result.output or "(no output)"
            for line in _truncate(body, MAX_OUTPUT_CHARS).splitlines():
                parts.append(f"  | {line}")
    return "\n".join(parts)


def build_raw_appendix(results: list[CollectionResult], lang: str = "en") -> str:
    """Build a Markdown appendix containing the raw collected command output."""
    lbl = _labels(lang)
    lines: list[str] = [f"## {lbl['appendix']}", ""]
    for res in results:
        lines.append(f"### {res.title}")
        if res.error:
            lines.append(f"> {lbl['category_error']}: {res.error}")
            lines.append("")
            continue
        for check in res.checks:
            status = "ok" if check.result.ok else f"exit={check.result.exit_code}"
            lines.append(f"#### {check.title}  `({status}, {check.result.duration_ms:.0f} ms)`")
            lines.append("")
            lines.append("```bash")
            lines.append(f"$ {check.command}")
            lines.append("```")
            lines.append("")
            lines.append("```text")
            lines.append((check.result.output or lbl["no_output"]).rstrip())
            lines.append("```")
            lines.append("")
    return "\n".join(lines)


def assemble_report(
    *,
    target_description: str,
    analysis_markdown: str,
    results: list[CollectionResult],
    model_id: str,
    timestamp: datetime | None = None,
    include_raw: bool = True,
    lang: str = "en",
) -> str:
    """Combine LLM analysis, metadata, and the raw-data appendix into one document."""
    lbl = _labels(lang)
    ts = timestamp or datetime.now()
    header = [
        f"# {lbl['title']}",
        "",
        f"- **{lbl['target']}:** {target_description}",
        f"- **{lbl['generated']}:** {ts.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **{lbl['model']}:** {model_id}",
        f"- **{lbl['categories']}:** {len(results)}",
        "",
        "---",
        "",
    ]
    body = [analysis_markdown.strip(), ""]
    if include_raw:
        body.append("---")
        body.append("")
        body.append(build_raw_appendix(results, lang=lang))
    return "\n".join(header + body)
