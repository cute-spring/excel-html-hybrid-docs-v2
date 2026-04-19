from __future__ import annotations

from typing import Any


def _anchor_intersects_range(anchor: dict[str, Any], col_min: int, row_min: int, col_max: int, row_max: int) -> bool:
    start = anchor.get("from") or {}
    end = anchor.get("to") or start
    a_col_min = min(start.get("col", 0), end.get("col", 0))
    a_col_max = max(start.get("col", 0), end.get("col", 0))
    a_row_min = min(start.get("row", 0), end.get("row", 0))
    a_row_max = max(start.get("row", 0), end.get("row", 0))
    return not (
        a_col_max < col_min or
        a_col_min > col_max or
        a_row_max < row_min or
        a_row_min > row_max
    )


def _range_to_zero_based_bbox(range_str: str) -> tuple[int, int, int, int]:
    # Very small parser for ranges like B10:H20
    start, end = range_str.split(":")
    def split_ref(ref: str) -> tuple[int, int]:
        letters = "".join(ch for ch in ref if ch.isalpha()).upper()
        digits = "".join(ch for ch in ref if ch.isdigit())
        col = 0
        for ch in letters:
            col = col * 26 + (ord(ch) - ord("A") + 1)
        return col - 1, int(digits) - 1
    c1, r1 = split_ref(start)
    c2, r2 = split_ref(end)
    return min(c1, c2), min(r1, r2), max(c1, c2), max(r1, r2)


def detect_configured_flow_regions(
    sheet_name: str,
    template_sheet: dict[str, Any] | None,
    drawing_anchors: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Combine config ranges and drawing anchors into richer flow-region records."""
    if not template_sheet:
        return []

    detected: list[dict[str, Any]] = []
    for flow in template_sheet.get("flow_regions", []):
        range_str = flow.get("range")
        if not range_str:
            continue

        col_min, row_min, col_max, row_max = _range_to_zero_based_bbox(range_str)
        matched_anchors = [
            anchor for anchor in drawing_anchors
            if _anchor_intersects_range(anchor, col_min, row_min, col_max, row_max)
        ]

        detected.append(
            {
                "sheet_name": sheet_name,
                "range": range_str,
                "parser": flow.get("parser", "manual_mermaid"),
                "mermaid": flow.get("mermaid"),
                "matched_anchor_count": len(matched_anchors),
                "anchor_text_hints": [
                    text
                    for anchor in matched_anchors
                    for text in anchor.get("text_hints", [])
                ][:20],
            }
        )
    return detected


def detect_flow_hints_from_drawings(
    drawing_anchors: list[dict[str, Any]],
    min_hint_count: int = 1,
) -> list[dict[str, Any]]:
    """Return drawing anchors that look like potential flowchart regions.

    Current heuristic:
    - anchor has text hints
    - anchor spans more than one cell in either direction
    """
    results: list[dict[str, Any]] = []
    for anchor in drawing_anchors:
        start = anchor.get("from") or {}
        end = anchor.get("to") or {}
        width = abs(end.get("col", start.get("col", 0)) - start.get("col", 0))
        height = abs(end.get("row", start.get("row", 0)) - start.get("row", 0))
        text_hints = anchor.get("text_hints", [])

        if len(text_hints) >= min_hint_count and (width >= 1 or height >= 1):
            results.append(
                {
                    "anchor_type": anchor.get("anchor_type"),
                    "from": start,
                    "to": end,
                    "text_hints": text_hints,
                    "likely_flowchart": True,
                }
            )
    return results
