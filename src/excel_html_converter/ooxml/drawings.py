from __future__ import annotations

from pathlib import Path
from typing import Any
from zipfile import ZipFile
import xml.etree.ElementTree as ET


NS = {
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _safe_parse_xml(content: bytes) -> ET.Element | None:
    try:
        return ET.fromstring(content)
    except ET.ParseError:
        return None


def list_drawing_parts(workbook_path: str | Path) -> list[str]:
    """Return drawing XML part paths from the xlsx archive."""
    workbook_path = Path(workbook_path)
    with ZipFile(workbook_path, "r") as zf:
        return sorted(
            name for name in zf.namelist()
            if name.startswith("xl/drawings/") and name.endswith(".xml")
        )


def extract_drawing_anchors(workbook_path: str | Path) -> list[dict[str, Any]]:
    """Extract a lightweight summary of drawing anchors from OOXML.

    Phase-1 goal:
    - find available drawing xml parts
    - capture oneCellAnchor / twoCellAnchor positions
    - include simple text hints if present

    This is not yet a full shape parser.
    """
    workbook_path = Path(workbook_path)
    results: list[dict[str, Any]] = []

    with ZipFile(workbook_path, "r") as zf:
        drawing_parts = list_drawing_parts(workbook_path)
        for part in drawing_parts:
            try:
                content = zf.read(part)
            except KeyError:
                continue

            root = _safe_parse_xml(content)
            if root is None:
                continue

            for anchor_tag in ("oneCellAnchor", "twoCellAnchor"):
                for anchor in root.findall(f"xdr:{anchor_tag}", NS):
                    from_el = anchor.find("xdr:from", NS)
                    to_el = anchor.find("xdr:to", NS)

                    def get_pos(node: ET.Element | None) -> dict[str, int] | None:
                        if node is None:
                            return None
                        col = node.findtext("xdr:col", default="0", namespaces=NS)
                        row = node.findtext("xdr:row", default="0", namespaces=NS)
                        col_off = node.findtext("xdr:colOff", default="0", namespaces=NS)
                        row_off = node.findtext("xdr:rowOff", default="0", namespaces=NS)
                        return {
                            "col": int(col),
                            "row": int(row),
                            "colOff": int(col_off),
                            "rowOff": int(row_off),
                        }

                    text_hints = []
                    for t in anchor.findall(".//a:t", NS):
                        if t.text:
                            text_hints.append(t.text)

                    results.append(
                        {
                            "part": part,
                            "anchor_type": anchor_tag,
                            "from": get_pos(from_el),
                            "to": get_pos(to_el),
                            "text_hints": text_hints[:10],
                        }
                    )

    return results
