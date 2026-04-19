from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_scan_report(
    *,
    source_file: str,
    status: str,
    scanner_result: dict[str, Any] | None = None,
    warnings: list[dict[str, Any]] | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    scanner_result = scanner_result or {}
    drawing_summary = scanner_result.get("drawing_summary", {})
    page_candidates = scanner_result.get("page_candidates", [])
    flow_detection = scanner_result.get("flow_detection", {})

    return {
        "report_type": "scan",
        "generated_at": utc_now_iso(),
        "source_file": source_file,
        "status": status,
        "summary": {
            "sheet_count": scanner_result.get("sheet_count", 0),
            "drawing_part_count": drawing_summary.get("drawing_part_count", 0),
            "drawing_anchor_count": drawing_summary.get("anchor_count", 0),
            "page_candidate_count": len(page_candidates),
            "configured_flow_region_count": flow_detection.get("configured_flow_region_count", 0),
            "configured_flow_region_with_anchor_matches": flow_detection.get("configured_flow_region_with_anchor_matches", 0),
            "flow_hint_count": flow_detection.get("flow_hint_count", 0),
            "warning_count": len(warnings or []),
            "error_count": len(errors or []),
        },
        "scanner_result": scanner_result,
        "warnings": warnings or [],
        "errors": errors or [],
    }


def build_convert_report(
    *,
    source_file: str,
    status: str,
    mode: str,
    output_html_files: list[str] | None = None,
    ir_file: str | None = None,
    assets: list[str] | None = None,
    warnings: list[dict[str, Any]] | None = None,
    errors: list[dict[str, Any]] | None = None,
    flow_summary: dict[str, Any] | None = None,
    page_selection: list[str] | None = None,
    llm_enhancements: dict[str, Any] | None = None,
) -> dict[str, Any]:
    llm_enhancements = llm_enhancements or {
        "enabled": False,
        "model": None,
        "region_count": 0,
        "success_count": 0,
        "review_required_count": 0,
        "regions": [],
    }
    return {
        "report_type": "convert",
        "generated_at": utc_now_iso(),
        "source_file": source_file,
        "status": status,
        "mode": mode,
        "outputs": {
            "html_files": output_html_files or [],
            "ir_file": ir_file,
            "assets": assets or [],
        },
        "summary": {
            "html_file_count": len(output_html_files or []),
            "asset_count": len(assets or []),
            "selected_page_count": len(page_selection or []),
            "warning_count": len(warnings or []),
            "error_count": len(errors or []),
        },
        "flow_summary": flow_summary or {},
        "page_selection": page_selection or [],
        "llm_enhancements": llm_enhancements,
        "warnings": warnings or [],
        "errors": errors or [],
    }


def write_report(report: dict[str, Any], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path
