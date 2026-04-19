from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from excel_html_converter.config.loader import (
    ConfigLoaderError,
    load_template_config,
    merge_with_app_defaults,
)
from excel_html_converter.enhance.accordions import enhance_accordion_for_sheet_html
from excel_html_converter.enhance.flow_mermaid import enhance_flow_regions_for_sheet_html
from excel_html_converter.enhance.navigation import enhance_navigation_for_sheet_html
from excel_html_converter.llm.client import build_llm_client
from excel_html_converter.llm.config import LLMConfig
from excel_html_converter.llm.schema import build_flow_evidence_packet
from excel_html_converter.llm.service import LLMService
from excel_html_converter.ir.builder import build_ir_from_scan_result
from excel_html_converter.ooxml.drawings import extract_drawing_anchors
from excel_html_converter.ooxml.relations import map_sheet_names_to_drawing_targets
from excel_html_converter.report.reporter import (
    build_convert_report,
    build_scan_report,
    write_report,
)
from excel_html_converter.semantic.flow_detector import (
    detect_configured_flow_regions,
    detect_flow_hints_from_drawings,
)
from excel_html_converter.visual.base_exporter import export_sheet_to_html
from excel_html_converter.workbook.scanner import scan_workbook

app = typer.Typer(help="Convert complex Excel workbooks into structured HTML.")


def _build_flow_detection_summary(input_path: Path, template) -> dict:
    sheet_to_drawing = map_sheet_names_to_drawing_targets(input_path)
    all_anchors = extract_drawing_anchors(input_path)

    part_to_anchors: dict[str, list[dict]] = {}
    for anchor in all_anchors:
        part = anchor.get("part")
        if not part:
            continue
        part_to_anchors.setdefault(part, []).append(anchor)

    configured_regions = []
    for sheet_name, template_sheet in template.sheets.items():
        drawing_targets = sheet_to_drawing.get(sheet_name, [])
        drawing_anchors = []
        for target in drawing_targets:
            drawing_anchors.extend(part_to_anchors.get(target, []))
        configured_regions.extend(
            detect_configured_flow_regions(
                sheet_name=sheet_name,
                template_sheet=template_sheet.model_dump(),
                drawing_anchors=drawing_anchors,
            )
        )

    hints = detect_flow_hints_from_drawings(all_anchors)
    return {
        "configured_flow_region_count": len(configured_regions),
        "configured_flow_region_with_anchor_matches": len(
            [item for item in configured_regions if item.get("matched_anchor_count", 0) > 0]
        ),
        "flow_hint_count": len(hints),
        "configured_regions": configured_regions,
        "flow_hints": hints,
    }


def _build_llm_enhancements(flow_summary: dict) -> dict:
    configured_regions = flow_summary.get("configured_regions", [])
    llm_config = LLMConfig.from_env(default_provider="fake", default_model="fake-llm")
    service = LLMService(client=build_llm_client(llm_config), config=llm_config)

    region_results = []
    for index, region in enumerate(configured_regions, start=1):
        packet = build_flow_evidence_packet(flow_summary, region, region_index=index)
        result = service.summarize_flow_region(packet)
        region_results.append(result)

    return {
        "enabled": bool(region_results),
        "model": llm_config.model,
        "region_count": len(region_results),
        "success_count": len([item for item in region_results if not item.needs_human_review]),
        "review_required_count": len([item for item in region_results if item.needs_human_review]),
        "regions": [
            {
                "sheet_name": item.evidence.sheet_name,
                "range": item.evidence.range,
                "region_id": item.evidence.region_id,
                "summary": item.summary,
                "confidence": item.confidence,
                "semantic_region_type": item.semantic_region_type,
                "suggested_mermaid": item.suggested_mermaid,
                "needs_human_review": item.needs_human_review,
            }
            for item in region_results
        ],
    }


@app.command()
def scan(
    input_path: Path,
    out: Path = typer.Option(Path("output"), help="Output directory"),
    config: Optional[Path] = typer.Option(None, help="Optional template YAML for richer flow detection"),
    read_formulas: bool = typer.Option(False, help="Read formulas instead of cached values"),
    emit_ir: bool = typer.Option(True, help="Also write a basic IR JSON file"),
) -> None:
    try:
        scan_result = scan_workbook(input_path, read_formulas=read_formulas)
        if config is not None:
            template = load_template_config(config)
            scan_result["flow_detection"] = _build_flow_detection_summary(input_path, template)

        out.mkdir(parents=True, exist_ok=True)

        report = build_scan_report(
            source_file=str(input_path),
            status="success",
            scanner_result=scan_result,
        )
        report_path = write_report(report, out / "scan_report.json")
        typer.echo(f"Scan report written to {report_path}")

        if emit_ir:
            ir_doc = build_ir_from_scan_result(scan_result)
            ir_path = out / "scan_ir.json"
            ir_path.write_text(
                json.dumps(ir_doc.model_dump(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            typer.echo(f"IR written to {ir_path}")

    except Exception as exc:  # pragma: no cover
        out.mkdir(parents=True, exist_ok=True)
        report = build_scan_report(
            source_file=str(input_path),
            status="failed",
            warnings=[],
            errors=[{"code": "SCAN_FAILED", "message": str(exc)}],
        )
        report_path = write_report(report, out / "scan_report.json")
        typer.echo(f"Scan failed. Report written to {report_path}")
        raise typer.Exit(code=1)


@app.command()
def convert(
    input_path: Path,
    config: Path = typer.Option(..., help="Path to template YAML"),
    out: Path = typer.Option(Path("output"), help="Output directory"),
    mode: str = typer.Option("fidelity", help="Output mode"),
    emit_ir: bool = typer.Option(True, help="Write IR JSON"),
) -> None:
    try:
        template = load_template_config(config)
        settings = merge_with_app_defaults(template)
        scan_result = scan_workbook(input_path, read_formulas=False)
        flow_summary = _build_flow_detection_summary(input_path, template)
        scan_result["flow_detection"] = flow_summary

        out.mkdir(parents=True, exist_ok=True)
        html_dir = out / "html"
        html_dir.mkdir(parents=True, exist_ok=True)

        candidate_names = [item["sheet_name"] for item in scan_result.get("page_candidates", [])]
        target_sheets = [
            sheet for sheet in scan_result.get("sheets", [])
            if not candidate_names or sheet["sheet_name"] in candidate_names
        ]

        output_html_files: list[str] = []
        include_hidden = bool(settings["html"]["include_hidden_rows"] or settings["html"]["include_hidden_columns"])

        for sheet in target_sheets:
            sheet_name = sheet["sheet_name"]
            html_path = html_dir / f"{sheet_name}.html"
            export_sheet_to_html(
                workbook_path=input_path,
                sheet_name=sheet_name,
                output_path=html_path,
                include_hidden=include_hidden,
            )
            enhance_navigation_for_sheet_html(html_path, sheet)
            enhance_accordion_for_sheet_html(html_path, sheet)

            template_sheet = template.sheets.get(sheet_name)
            flow_regions = []
            if template_sheet:
                flow_regions = [
                    region.model_dump()
                    for region in template_sheet.flow_regions
                    if region.parser == "manual_mermaid"
                ]
            enhance_flow_regions_for_sheet_html(
                html_path=html_path,
                sheet_name=sheet_name,
                flow_regions=flow_regions,
            )

            output_html_files.append(str(html_path))

        ir_file = None
        if emit_ir and settings["reporting"]["write_ir"]:
            ir_doc = build_ir_from_scan_result(
                scan_result,
                mode=mode or settings["workbook"]["default_mode"],
            )
            ir_path = out / "convert_ir.json"
            ir_path.write_text(
                json.dumps(ir_doc.model_dump(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            ir_file = str(ir_path)

        report = build_convert_report(
            source_file=str(input_path),
            status="success",
            mode=mode or settings["workbook"]["default_mode"],
            output_html_files=output_html_files,
            ir_file=ir_file,
            assets=[],
            warnings=[],
            errors=[],
            flow_summary=flow_summary,
            page_selection=[sheet["sheet_name"] for sheet in target_sheets],
            llm_enhancements=_build_llm_enhancements(flow_summary),
        )
        report_path = write_report(report, out / "convert_report.json")
        typer.echo(f"Convert report written to {report_path}")

    except ConfigLoaderError as exc:
        out.mkdir(parents=True, exist_ok=True)
        report = build_convert_report(
            source_file=str(input_path),
            status="failed",
            mode=mode,
            output_html_files=[],
            ir_file=None,
            assets=[],
            warnings=[],
            errors=[{"code": "INVALID_CONFIG", "message": str(exc)}],
            flow_summary={},
            page_selection=[],
            llm_enhancements=None,
        )
        report_path = write_report(report, out / "convert_report.json")
        typer.echo(f"Invalid config. Report written to {report_path}")
        raise typer.Exit(code=1)
    except Exception as exc:  # pragma: no cover
        out.mkdir(parents=True, exist_ok=True)
        report = build_convert_report(
            source_file=str(input_path),
            status="failed",
            mode=mode,
            output_html_files=[],
            ir_file=None,
            assets=[],
            warnings=[],
            errors=[{"code": "CONVERT_FAILED", "message": str(exc)}],
            flow_summary={},
            page_selection=[],
            llm_enhancements=None,
        )
        report_path = write_report(report, out / "convert_report.json")
        typer.echo(f"Convert failed. Report written to {report_path}")
        raise typer.Exit(code=1)


@app.command()
def batch(
    input_dir: Path,
    config_dir: Path = typer.Option(..., help="Directory of template configs"),
    out: Path = typer.Option(Path("output"), help="Output directory"),
) -> None:
    out.mkdir(parents=True, exist_ok=True)
    workbook_files = sorted(
        [
            p
            for p in input_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in {".xlsx", ".xlsm"}
        ]
    )

    summary = {
        "input_dir": str(input_dir),
        "config_dir": str(config_dir),
        "file_count": len(workbook_files),
        "results": [],
    }

    for workbook_path in workbook_files:
        item_out = out / workbook_path.stem
        item_out.mkdir(parents=True, exist_ok=True)
        try:
            scan_result = scan_workbook(workbook_path)
            report = build_scan_report(
                source_file=str(workbook_path),
                status="success",
                scanner_result=scan_result,
            )
            report_path = write_report(report, item_out / "scan_report.json")
            summary["results"].append(
                {"file": str(workbook_path), "status": "success", "report": str(report_path)}
            )
        except Exception as exc:  # pragma: no cover
            report = build_scan_report(
                source_file=str(workbook_path),
                status="failed",
                scanner_result={},
                warnings=[],
                errors=[{"code": "SCAN_FAILED", "message": str(exc)}],
            )
            report_path = write_report(report, item_out / "scan_report.json")
            summary["results"].append(
                {"file": str(workbook_path), "status": "failed", "report": str(report_path)}
            )

    summary_path = out / "batch_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    typer.echo(f"Batch summary written to {summary_path}")
