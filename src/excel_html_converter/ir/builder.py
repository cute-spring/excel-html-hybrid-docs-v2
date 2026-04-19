from __future__ import annotations

from typing import Any

from excel_html_converter.enhance.navigation import extract_navigation_items_from_scan_sheet
from excel_html_converter.ir.models import Block, IRDocument, NavigationItem, Page, WarningItem, WorkbookMeta


def _infer_title(sheet: dict[str, Any]) -> str:
    return sheet["sheet_name"]


def _build_page_from_sheet(sheet: dict[str, Any]) -> Page:
    blocks: list[Block] = [
        Block(
            id=f"{sheet['sheet_name']}_heading",
            type="heading",
            text=_infer_title(sheet),
        )
    ]

    if sheet.get("hyperlink_count", 0) > 0:
        blocks.append(
            Block(
                id=f"{sheet['sheet_name']}_nav_note",
                type="note",
                text=f"Detected {sheet['hyperlink_count']} hyperlink(s) on this sheet.",
            )
        )

    if sheet.get("hidden_row_count", 0) > 0 or sheet.get("hidden_column_count", 0) > 0:
        blocks.append(
            Block(
                id=f"{sheet['sheet_name']}_collapse_note",
                type="note",
                text=(
                    f"Hidden rows: {sheet.get('hidden_row_count', 0)}, "
                    f"hidden columns: {sheet.get('hidden_column_count', 0)}."
                ),
            )
        )

    if sheet.get("drawing_anchor_count", 0) > 0:
        hints = ", ".join(sheet.get("drawing_text_hints", [])[:5])
        blocks.append(
            Block(
                id=f"{sheet['sheet_name']}_drawing_note",
                type="note",
                text=f"Detected {sheet.get('drawing_anchor_count', 0)} drawing anchor(s). Hints: {hints}",
            )
        )

    warnings: list[WarningItem] = []
    if sheet.get("merged_range_count", 0) > 100:
        warnings.append(
            WarningItem(
                code="HIGH_MERGE_COUNT",
                message="Sheet has a high number of merged ranges; visual fidelity may need extra care.",
            )
        )

    navigation = [
        NavigationItem(
            label=item["label"],
            target_sheet=item.get("target_sheet"),
        )
        for item in extract_navigation_items_from_scan_sheet(sheet)
    ]

    return Page(
        id=f"page_{sheet['sheet_name']}",
        sheet_name=sheet["sheet_name"],
        title=_infer_title(sheet),
        navigation=navigation,
        blocks=blocks,
        warnings=warnings,
    )


def build_ir_from_scan_result(scan_result: dict[str, Any], mode: str = "fidelity") -> IRDocument:
    candidate_names = {item["sheet_name"] for item in scan_result.get("page_candidates", [])}
    source_sheets = scan_result.get("sheets", [])
    if candidate_names:
        source_sheets = [sheet for sheet in source_sheets if sheet["sheet_name"] in candidate_names]

    pages = [_build_page_from_sheet(sheet) for sheet in source_sheets]
    workbook = WorkbookMeta(
        source_file=scan_result.get("source_file", ""),
        sheet_count=scan_result.get("sheet_count", len(pages)),
        mode=mode,
    )
    return IRDocument(workbook=workbook, pages=pages)
