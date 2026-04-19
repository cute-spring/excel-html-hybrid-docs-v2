from __future__ import annotations

from typing import Any


def score_sheet_as_page(sheet: dict[str, Any]) -> int:
    """Heuristic score to decide whether a sheet looks like a user-facing page.

    Positive signals:
    - has hyperlinks
    - has merged ranges
    - has hidden rows or groups
    - moderate visible size

    Negative signals:
    - empty or tiny sheet
    """
    score = 0
    max_row = int(sheet.get("max_row", 0) or 0)
    max_column = int(sheet.get("max_column", 0) or 0)

    if max_row >= 5 and max_column >= 3:
        score += 2
    if sheet.get("hyperlink_count", 0) > 0:
        score += 2
    if sheet.get("merged_range_count", 0) > 0:
        score += 2
    if sheet.get("hidden_row_count", 0) > 0:
        score += 1
    if len(sheet.get("row_groups", [])) > 0:
        score += 1
    if sheet.get("sheet_state") == "visible":
        score += 1
    if max_row <= 2 or max_column <= 1:
        score -= 2
    return score


def detect_pages(scan_result: dict[str, Any], threshold: int = 3) -> list[dict[str, Any]]:
    """Return sheets that likely represent pages/interactive views."""
    pages = []
    for sheet in scan_result.get("sheets", []):
        score = score_sheet_as_page(sheet)
        if score >= threshold:
            pages.append(
                {
                    "sheet_name": sheet["sheet_name"],
                    "score": score,
                    "reasons": {
                        "hyperlink_count": sheet.get("hyperlink_count", 0),
                        "merged_range_count": sheet.get("merged_range_count", 0),
                        "hidden_row_count": sheet.get("hidden_row_count", 0),
                        "row_group_count": len(sheet.get("row_groups", [])),
                    },
                }
            )
    return pages
