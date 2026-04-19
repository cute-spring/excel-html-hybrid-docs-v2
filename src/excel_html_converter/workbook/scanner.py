from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from excel_html_converter.ooxml.drawings import extract_drawing_anchors
from excel_html_converter.ooxml.relations import map_sheet_names_to_drawing_targets
from excel_html_converter.semantic.page_detector import detect_pages


def _compact_cell_range(cells: list[str], limit: int = 10) -> list[str]:
    if len(cells) <= limit:
        return cells
    return cells[:limit] + [f"...(+{len(cells) - limit} more)"]


def scan_workbook(
    path: str | Path,
    read_formulas: bool = False,
    include_drawings: bool = True,
    include_page_detection: bool = True,
) -> dict[str, Any]:
    """Scan workbook structure and return a JSON-serializable summary."""
    workbook_path = Path(path)
    if not workbook_path.exists():
        raise FileNotFoundError(f"Workbook not found: {workbook_path}")

    wb = load_workbook(
        filename=workbook_path,
        data_only=not read_formulas,
        keep_links=True,
    )

    sheet_to_drawing_targets = {}
    drawing_anchors = []
    if include_drawings:
        sheet_to_drawing_targets = map_sheet_names_to_drawing_targets(workbook_path)
        drawing_anchors = extract_drawing_anchors(workbook_path)

    result: dict[str, Any] = {
        "source_file": str(workbook_path),
        "sheet_count": len(wb.sheetnames),
        "sheet_names": list(wb.sheetnames),
        "sheets": [],
        "warnings": [],
        "drawing_summary": {
            "drawing_part_count": len(
                {target for targets in sheet_to_drawing_targets.values() for target in targets}
            ),
            "anchor_count": len(drawing_anchors),
            "sheet_to_drawing_targets": sheet_to_drawing_targets,
        } if include_drawings else {},
    }

    part_to_anchors: dict[str, list[dict[str, Any]]] = {}
    for anchor in drawing_anchors:
        part = anchor.get("part")
        if not part:
            continue
        part_to_anchors.setdefault(part, []).append(anchor)

    for ws in wb.worksheets:
        hidden_rows: list[int] = []
        row_groups: list[dict[str, Any]] = []
        for idx, dim in ws.row_dimensions.items():
            if dim.hidden:
                hidden_rows.append(idx)
            if dim.outline_level:
                row_groups.append(
                    {
                        "row": idx,
                        "outline_level": dim.outline_level,
                        "hidden": bool(dim.hidden),
                    }
                )

        hidden_cols: list[str] = []
        col_groups: list[dict[str, Any]] = []
        for key, dim in ws.column_dimensions.items():
            if dim.hidden:
                hidden_cols.append(str(key))
            if dim.outline_level:
                col_groups.append(
                    {
                        "column": str(key),
                        "outline_level": dim.outline_level,
                        "hidden": bool(dim.hidden),
                    }
                )

        hyperlinks: list[dict[str, Any]] = []
        for row in ws.iter_rows():
            for cell in row:
                if cell.hyperlink:
                    hyperlinks.append(
                        {
                            "cell": cell.coordinate,
                            "display": cell.value,
                            "target": cell.hyperlink.target,
                            "location": getattr(cell.hyperlink, "location", None),
                        }
                    )

        merged_ranges = [str(rng) for rng in ws.merged_cells.ranges]
        drawing_targets = sheet_to_drawing_targets.get(ws.title, [])
        sheet_drawings = []
        for target in drawing_targets:
            sheet_drawings.extend(part_to_anchors.get(target, []))

        result["sheets"].append(
            {
                "sheet_name": ws.title,
                "sheet_state": ws.sheet_state,
                "max_row": ws.max_row,
                "max_column": ws.max_column,
                "dimension": ws.calculate_dimension(),
                "freeze_panes": str(ws.freeze_panes) if ws.freeze_panes else None,
                "merged_ranges": _compact_cell_range(merged_ranges, limit=20),
                "merged_range_count": len(merged_ranges),
                "hidden_rows": _compact_cell_range([str(r) for r in hidden_rows], limit=30),
                "hidden_row_count": len(hidden_rows),
                "hidden_columns": _compact_cell_range(hidden_cols, limit=30),
                "hidden_column_count": len(hidden_cols),
                "row_groups": row_groups[:50],
                "column_groups": col_groups[:50],
                "hyperlinks": hyperlinks[:100],
                "hyperlink_count": len(hyperlinks),
                "drawing_targets": drawing_targets,
                "drawing_anchor_count": len(sheet_drawings),
                "drawing_text_hints": [
                    text
                    for anchor in sheet_drawings
                    for text in anchor.get("text_hints", [])
                ][:30],
            }
        )

    if include_page_detection:
        result["page_candidates"] = detect_pages(result, threshold=3)
    else:
        result["page_candidates"] = []

    return result
