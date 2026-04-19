from __future__ import annotations

from pathlib import Path
from typing import Any
from zipfile import ZipFile
import xml.etree.ElementTree as ET


REL_NS = {
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _safe_parse_xml(content: bytes) -> ET.Element | None:
    try:
        return ET.fromstring(content)
    except ET.ParseError:
        return None


def list_worksheet_parts(workbook_path: str | Path) -> list[str]:
    workbook_path = Path(workbook_path)
    with ZipFile(workbook_path, "r") as zf:
        return sorted(
            name for name in zf.namelist()
            if name.startswith("xl/worksheets/") and name.endswith(".xml") and "/_rels/" not in name
        )


def map_sheet_names_to_parts(workbook_path: str | Path) -> dict[str, str]:
    """Map workbook sheet names to worksheet part paths.

    Example output:
    {
      "Exam1": "xl/worksheets/sheet1.xml"
    }
    """
    workbook_path = Path(workbook_path)
    with ZipFile(workbook_path, "r") as zf:
        workbook_xml = _safe_parse_xml(zf.read("xl/workbook.xml"))
        workbook_rels = _safe_parse_xml(zf.read("xl/_rels/workbook.xml.rels"))
        if workbook_xml is None or workbook_rels is None:
            return {}

        rid_to_target: dict[str, str] = {}
        for rel in workbook_rels.findall("rel:Relationship", REL_NS):
            rid = rel.attrib.get("Id")
            target = rel.attrib.get("Target")
            if rid and target:
                target = target.lstrip("/")
                if not target.startswith("xl/"):
                    target = "xl/" + target.lstrip("/")
                rid_to_target[rid] = target

        mapping: dict[str, str] = {}
        for sheet in workbook_xml.findall("x:sheets/x:sheet", REL_NS):
            name = sheet.attrib.get("name")
            rid = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            if name and rid and rid in rid_to_target:
                mapping[name] = rid_to_target[rid]
        return mapping


def map_worksheet_parts_to_drawing_targets(workbook_path: str | Path) -> dict[str, list[str]]:
    """Map worksheet xml parts to drawing targets via worksheet rels.

    Example output:
    {
      "xl/worksheets/sheet1.xml": ["xl/drawings/drawing1.xml"]
    }
    """
    workbook_path = Path(workbook_path)
    with ZipFile(workbook_path, "r") as zf:
        mapping: dict[str, list[str]] = {}
        for ws_part in list_worksheet_parts(workbook_path):
            ws_name = Path(ws_part).name
            rels_part = f"xl/worksheets/_rels/{ws_name}.rels"
            if rels_part not in zf.namelist():
                mapping[ws_part] = []
                continue

            rels_xml = _safe_parse_xml(zf.read(rels_part))
            if rels_xml is None:
                mapping[ws_part] = []
                continue

            drawing_targets: list[str] = []
            for rel in rels_xml.findall("rel:Relationship", REL_NS):
                rel_type = rel.attrib.get("Type", "")
                target = rel.attrib.get("Target")
                if "drawing" in rel_type and target:
                    base_dir = Path(ws_part).parent
                    normalized = str((base_dir / target).as_posix())
                    normalized = normalized.replace("xl/worksheets/../", "xl/")
                    normalized = normalized.replace("xl/worksheets/", "xl/worksheets/")
                    while "/../" in normalized:
                        normalized = normalized.replace("/../", "/")
                    if normalized.startswith("xl/worksheets/"):
                        normalized = normalized.replace("xl/worksheets/", "xl/", 1)
                    drawing_targets.append(normalized)
            mapping[ws_part] = drawing_targets
        return mapping


def map_sheet_names_to_drawing_targets(workbook_path: str | Path) -> dict[str, list[str]]:
    sheet_to_part = map_sheet_names_to_parts(workbook_path)
    ws_to_drawing = map_worksheet_parts_to_drawing_targets(workbook_path)
    return {
        sheet_name: ws_to_drawing.get(ws_part, [])
        for sheet_name, ws_part in sheet_to_part.items()
    }
