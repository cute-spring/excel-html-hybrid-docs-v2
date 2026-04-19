from pathlib import Path
from zipfile import ZipFile

from openpyxl import Workbook

from excel_html_converter.workbook.scanner import scan_workbook


def test_scan_workbook_with_drawings_and_pages(tmp_path: Path) -> None:
    workbook_path = tmp_path / "sample.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "Exam1"
    ws["A1"] = "Title"
    ws.merge_cells("A1:C1")
    ws["J2"] = "Next"
    ws.row_dimensions[5].hidden = True
    ws.row_dimensions[10].outline_level = 1
    wb.create_sheet("Exam2")
    wb.save(workbook_path)

    drawing_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
          xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <xdr:twoCellAnchor>
    <xdr:from>
      <xdr:col>1</xdr:col><xdr:row>9</xdr:row><xdr:colOff>0</xdr:colOff><xdr:rowOff>0</xdr:rowOff>
    </xdr:from>
    <xdr:to>
      <xdr:col>7</xdr:col><xdr:row>19</xdr:row><xdr:colOff>0</xdr:colOff><xdr:rowOff>0</xdr:rowOff>
    </xdr:to>
    <xdr:sp><xdr:txBody><a:p><a:r><a:t>Flow Hint</a:t></a:r></a:p></xdr:txBody></xdr:sp>
  </xdr:twoCellAnchor>
</xdr:wsDr>'''

    worksheet_rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId99" Type="drawing" Target="../drawings/drawing1.xml"/>
</Relationships>'''

    with ZipFile(workbook_path, "r") as zf:
        original_parts = {name: zf.read(name) for name in zf.namelist()}

    original_parts["xl/drawings/drawing1.xml"] = drawing_xml.encode("utf-8")
    original_parts["xl/worksheets/_rels/sheet1.xml.rels"] = worksheet_rels.encode("utf-8")

    with ZipFile(workbook_path, "w") as zf:
        for name, content in original_parts.items():
            zf.writestr(name, content)

    result = scan_workbook(workbook_path, include_drawings=True, include_page_detection=True)

    assert result["drawing_summary"]["drawing_part_count"] == 1
    assert result["drawing_summary"]["anchor_count"] == 1
    assert len(result["page_candidates"]) >= 1

    exam1 = [s for s in result["sheets"] if s["sheet_name"] == "Exam1"][0]
    assert exam1["drawing_anchor_count"] == 1
    assert "Flow Hint" in exam1["drawing_text_hints"]
