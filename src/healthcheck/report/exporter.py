"""Structured (JSON) export of collected assessment data."""

from __future__ import annotations

import json
from datetime import datetime

from healthcheck.collectors.base import CollectionResult


def results_to_dict(
    *,
    target_description: str,
    results: list[CollectionResult],
    model_id: str,
    timestamp: datetime,
) -> dict:
    """Serialize collection results into a JSON-friendly dictionary."""
    return {
        "schema_version": 1,
        "target": target_description,
        "generated": timestamp.isoformat(timespec="seconds"),
        "model_id": model_id,
        "categories": [
            {
                "name": res.name,
                "category": res.category,
                "title": res.title,
                "error": res.error,
                "checks": [
                    {
                        "title": chk.title,
                        "command": chk.command,
                        "exit_code": chk.result.exit_code,
                        "ok": chk.result.ok,
                        "timed_out": chk.result.timed_out,
                        "duration_ms": round(chk.result.duration_ms, 1),
                        "output": chk.result.output,
                    }
                    for chk in res.checks
                ],
            }
            for res in results
        ],
    }


def export_json(data: dict) -> str:
    """Render the export dictionary as pretty-printed JSON."""
    return json.dumps(data, ensure_ascii=False, indent=2)
