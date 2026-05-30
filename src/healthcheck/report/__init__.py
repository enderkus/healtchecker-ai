"""Report layer: data formatting, LLM analysis, and Markdown assembly."""

from healthcheck.report.builder import (
    assemble_report,
    build_raw_appendix,
    format_for_llm,
)
from healthcheck.report.exporter import export_json, results_to_dict

__all__ = [
    "assemble_report",
    "build_raw_appendix",
    "format_for_llm",
    "export_json",
    "results_to_dict",
]
