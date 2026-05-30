"""Engine that orchestrates the assessment flow: collect -> analyze -> report."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable

from healthcheck.collectors.base import Collector, CollectionResult
from healthcheck.config import AppConfig, TargetConfig
from healthcheck.executors import build_executor

ProgressFn = Callable[[str], None]


def collect_all(
    target: TargetConfig,
    collectors: list[Collector],
    on_progress: ProgressFn | None = None,
) -> tuple[str, list[CollectionResult]]:
    """Run all collectors against the target.

    Returns: (target_description, list_of_results)
    """
    results: list[CollectionResult] = []
    with build_executor(target) as executor:
        description = executor.description
        for collector in collectors:
            if on_progress:
                on_progress(collector.title)
            try:
                results.append(collector.collect(executor))
            except Exception as exc:  # keep going even if a collector fails
                res = CollectionResult(
                    name=collector.name,
                    category=collector.category,
                    title=collector.title,
                    error=f"{type(exc).__name__}: {exc}",
                )
                results.append(res)
    return description, results


async def run_assessment(
    config: AppConfig,
    target_name: str,
    *,
    output_dir: str | None = None,
    selected_collectors: list[str] | None = None,
    include_raw: bool = True,
    use_llm: bool = True,
    translate_to: list[str] | None = None,
    export_json: bool = False,
    on_progress: ProgressFn | None = None,
) -> list[Path]:
    """Run the full assessment flow and return the paths of the generated reports.

    The primary report is always in English. When `translate_to` contains language
    codes (e.g. ["tr"]) and the LLM is enabled, an additional translated report file
    is written per language (e.g. assessment_<target>_<ts>.tr.md).
    """
    from healthcheck.collectors.base import resolve_collectors
    from healthcheck.report.builder import assemble_report

    target = config.get_target(target_name)
    names = selected_collectors if selected_collectors is not None else config.collectors
    collectors = resolve_collectors(names or None)
    languages = translate_to if translate_to is not None else config.translate_to

    description, results = collect_all(target, collectors, on_progress=on_progress)
    timestamp = datetime.now()

    if use_llm:
        from healthcheck.kernel.analyzer import analyze

        if on_progress:
            on_progress("Analyzing with the LLM")
        analysis = await analyze(config.llm, description, results, timestamp=timestamp)
    else:
        analysis = (
            "## Executive Summary\n\n"
            "> LLM analysis was skipped (--no-llm). Only the raw collected data is included below.\n"
        )
        languages = []  # translation has nothing meaningful to translate without analysis

    out_dir = Path(output_dir or config.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_target = target_name.replace("/", "_")
    base_name = f"assessment_{safe_target}_{timestamp.strftime('%Y%m%d_%H%M%S')}"
    paths: list[Path] = []

    # Optional machine-readable export of the raw collected data.
    if export_json:
        from healthcheck.report.exporter import export_json as render_json
        from healthcheck.report.exporter import results_to_dict

        data = results_to_dict(
            target_description=description,
            results=results,
            model_id=config.llm.model_id,
            timestamp=timestamp,
        )
        json_path = out_dir / f"{base_name}.json"
        json_path.write_text(render_json(data), encoding="utf-8")
        paths.append(json_path)

    # Primary English report.
    report_en = assemble_report(
        target_description=description,
        analysis_markdown=analysis,
        results=results,
        model_id=config.llm.model_id,
        timestamp=timestamp,
        include_raw=include_raw,
        lang="en",
    )
    en_path = out_dir / f"{base_name}.md"
    en_path.write_text(report_en, encoding="utf-8")
    paths.append(en_path)

    # Optional translated reports.
    if languages:
        from healthcheck.kernel.analyzer import translate

        for lang in languages:
            if on_progress:
                on_progress(f"Translating report to '{lang}'")
            translated_analysis = await translate(config.llm, analysis, lang)
            report_tr = assemble_report(
                target_description=description,
                analysis_markdown=translated_analysis,
                results=results,
                model_id=config.llm.model_id,
                timestamp=timestamp,
                include_raw=include_raw,
                lang=lang,
            )
            tr_path = out_dir / f"{base_name}.{lang}.md"
            tr_path.write_text(report_tr, encoding="utf-8")
            paths.append(tr_path)

    return paths
