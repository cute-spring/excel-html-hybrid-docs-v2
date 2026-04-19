from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from excel_html_converter.visual.workbook_layout import (
    get_visible_column_layouts,
    get_visible_row_layouts,
)

def _style_to_css(cell: Any) -> str:
    parts: list[str] = [
        "border-collapse: collapse",
        "padding: 6px 8px",
        "vertical-align: middle",
        "font-family: Arial, sans-serif",
        "font-size: 13px",
        "white-space: pre-wrap",
    ]

    fill = cell.fill
    fill_color = getattr(fill, "fgColor", None)
    if (
        getattr(fill, "fill_type", None) == "solid"
        and fill_color
        and getattr(fill_color, "type", None) == "rgb"
        and fill_color.rgb
        and fill_color.rgb not in {"00000000", "FFFFFFFF"}
    ):
        color = fill_color.rgb[-6:]
        parts.append(f"background-color: #{color}")

    font = cell.font
    if font:
        if font.bold:
            parts.append("font-weight: bold")
        if font.italic:
            parts.append("font-style: italic")
        if font.sz:
            parts.append(f"font-size: {font.sz}px")
        font_color = font.color
        if font_color and getattr(font_color, "type", None) == "rgb" and font_color.rgb:
            if font_color.rgb not in {"00000000", "FFFFFFFF"}:
                parts.append(f"color: #{font_color.rgb[-6:]}")

    alignment = cell.alignment
    if alignment:
        if alignment.horizontal:
            parts.append(f"text-align: {alignment.horizontal}")
        if alignment.vertical:
            parts.append(f"vertical-align: {alignment.vertical}")
        if alignment.wrap_text:
            parts.append("white-space: pre-wrap")

    return "; ".join(parts)


def export_sheet_to_html(
    workbook_path: str | Path,
    sheet_name: str,
    output_path: str | Path,
    include_hidden: bool = False,
) -> Path:
    """Export a single worksheet to a basic HTML table preserving simple styles.

    This is intentionally a phase-1 baseline exporter. It focuses on:
    - visible table layout
    - merged cells
    - simple font/fill/alignment styles
    - cell values and hyperlinks

    It does not yet attempt to rebuild drawings, charts, or flow regions.
    """
    wb = load_workbook(workbook_path, data_only=True)
    if sheet_name not in wb.sheetnames:
        raise ValueError(f"Sheet not found: {sheet_name}")

    ws = wb[sheet_name]
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    merged_map: dict[tuple[int, int], tuple[int, int]] = {}
    merged_skip: set[tuple[int, int]] = set()
    for merged in ws.merged_cells.ranges:
        min_col, min_row, max_col, max_row = merged.bounds
        merged_map[(min_row, min_col)] = (max_row - min_row + 1, max_col - min_col + 1)
        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                if (row, col) != (min_row, min_col):
                    merged_skip.add((row, col))

    column_layouts = get_visible_column_layouts(ws, include_hidden=include_hidden)
    row_layouts = get_visible_row_layouts(ws, include_hidden=include_hidden)

    html_parts: list[str] = [
        "<!doctype html>",
        "<html>",
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{escape(sheet_name)}</title>",
        "<style>",
        "body { font-family: Arial, sans-serif; margin: 24px; }",
        ".sheet-title { font-size: 22px; font-weight: bold; margin-bottom: 16px; }",
        ".sheet-table { border-collapse: collapse; }",
        ".sheet-table td { border: 1px solid #cfcfcf; min-width: 72px; }",
        ".sheet-meta { color: #666; margin-bottom: 12px; font-size: 12px; }",
        "</style>",
        "</head>",
        "<body>",
        f'<div class="sheet-title">{escape(sheet_name)}</div>',
        f'<div class="sheet-meta">Generated from workbook: {escape(str(workbook_path))}</div>',
        '<table class="sheet-table">',
        "<colgroup>",
    ]

    for column_layout in column_layouts:
        col_attrs: list[str] = []
        if css_width := column_layout.get("css_width"):
            col_attrs.append(f'style="width: {css_width}"')
        html_parts.append(f"<col {' '.join(col_attrs)}>" if col_attrs else "<col>")

    html_parts.append("</colgroup>")

    row_layout_map = {layout["index"]: layout for layout in row_layouts}

    for row_idx in range(1, ws.max_row + 1):
        row_layout = row_layout_map.get(row_idx)
        if row_layout is None:
            continue

        row_attrs: list[str] = []
        if css_height := row_layout.get("css_height"):
            row_attrs.append(f'style="height: {css_height}"')

        html_parts.append(f"<tr {' '.join(row_attrs)}>" if row_attrs else "<tr>")
        for column_layout in column_layouts:
            col_idx = int(column_layout["index"])
            if (row_idx, col_idx) in merged_skip:
                continue

            cell = ws.cell(row=row_idx, column=col_idx)
            value = "" if cell.value is None else str(cell.value)
            cell_html = escape(value)

            if cell.hyperlink and cell.hyperlink.target:
                cell_html = f'<a href="{escape(cell.hyperlink.target)}">{cell_html}</a>'

            attrs: list[str] = [f'style="{escape(_style_to_css(cell))}"']
            if (row_idx, col_idx) in merged_map:
                rowspan, colspan = merged_map[(row_idx, col_idx)]
                if rowspan > 1:
                    attrs.append(f'rowspan="{rowspan}"')
                if colspan > 1:
                    attrs.append(f'colspan="{colspan}"')

            html_parts.append(f"<td {' '.join(attrs)}>{cell_html}</td>")
        html_parts.append("</tr>")

    html_parts.extend(["</table>", "</body>", "</html>"])
    output_file.write_text("\n".join(html_parts), encoding="utf-8")
    return output_file
