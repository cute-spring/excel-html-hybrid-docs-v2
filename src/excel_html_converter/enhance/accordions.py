from __future__ import annotations

from pathlib import Path
from typing import Any


def sheet_has_grouped_rows(sheet: dict[str, Any]) -> bool:
    return bool(sheet.get("row_groups")) or sheet.get("hidden_row_count", 0) > 0


def build_accordion_summary_html(sheet: dict[str, Any]) -> str:
    hidden_count = sheet.get("hidden_row_count", 0)
    group_count = len(sheet.get("row_groups", []))
    return (
        '<details class="sheet-accordion">'
        '<summary>展开查看隐藏/分组信息</summary>'
        f'<div class="sheet-accordion-body">Hidden rows: {hidden_count}; grouped row markers: {group_count}</div>'
        '</details>'
    )


def inject_accordion_summary(html_text: str, sheet: dict[str, Any]) -> str:
    if not sheet_has_grouped_rows(sheet):
        return html_text

    block = build_accordion_summary_html(sheet)
    css = (
        "<style>"
        ".sheet-accordion { margin: 16px 0; padding: 8px 10px; border: 1px solid #d9dee5; border-radius: 8px; background: #fbfcfe; }"
        ".sheet-accordion summary { cursor: pointer; font-weight: 600; }"
        ".sheet-accordion-body { margin-top: 10px; color: #444; }"
        "</style>"
    )

    if "</head>" in html_text and ".sheet-accordion" not in html_text:
        html_text = html_text.replace("</head>", css + "\n</head>", 1)

    marker = '<table class="sheet-table">'
    if marker in html_text:
        return html_text.replace(marker, block + "\n" + marker, 1)
    return html_text


def enhance_accordion_for_sheet_html(html_path: str | Path, sheet: dict[str, Any]) -> Path:
    path = Path(html_path)
    html_text = path.read_text(encoding="utf-8")
    enhanced = inject_accordion_summary(html_text, sheet)
    path.write_text(enhanced, encoding="utf-8")
    return path
