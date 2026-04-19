from __future__ import annotations

from typing import Any

from openpyxl.utils import get_column_letter


def _row_height_to_css(height: float | int | None) -> str | None:
    if height is None:
        return None
    return f"{height}pt"


def _column_width_to_css(width: float | int | None) -> str | None:
    if width is None:
        return None
    return f"{width}ch"


def get_visible_column_layouts(sheet: Any, include_hidden: bool = False) -> list[dict[str, Any]]:
    layouts: list[dict[str, Any]] = []
    for col_idx in range(1, sheet.max_column + 1):
        column_letter = get_column_letter(col_idx)
        dimension = sheet.column_dimensions[column_letter]
        if not include_hidden and dimension.hidden:
            continue

        width_css = _column_width_to_css(dimension.width)
        layout: dict[str, Any] = {
            "index": col_idx,
            "letter": column_letter,
            "hidden": bool(dimension.hidden),
        }
        if width_css:
            layout["css_width"] = width_css
        layouts.append(layout)
    return layouts


def get_visible_row_layouts(sheet: Any, include_hidden: bool = False) -> list[dict[str, Any]]:
    layouts: list[dict[str, Any]] = []
    for row_idx in range(1, sheet.max_row + 1):
        dimension = sheet.row_dimensions[row_idx]
        if not include_hidden and dimension.hidden:
            continue

        height_css = _row_height_to_css(dimension.height)
        layout: dict[str, Any] = {
            "index": row_idx,
            "hidden": bool(dimension.hidden),
        }
        if height_css:
            layout["css_height"] = height_css
        layouts.append(layout)
    return layouts
