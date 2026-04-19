from pathlib import Path
from zipfile import ZipFile

from excel_html_converter.ooxml.drawings import extract_drawing_anchors, list_drawing_parts


def test_list_drawing_parts_and_extract_anchors(tmp_path: Path) -> None:
    workbook_path = tmp_path / "fake.xlsx"

    drawing_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
          xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <xdr:twoCellAnchor>
    <xdr:from>
      <xdr:col>1</xdr:col>
      <xdr:row>9</xdr:row>
      <xdr:colOff>0</xdr:colOff>
      <xdr:rowOff>0</xdr:rowOff>
    </xdr:from>
    <xdr:to>
      <xdr:col>7</xdr:col>
      <xdr:row>19</xdr:row>
      <xdr:colOff>0</xdr:colOff>
      <xdr:rowOff>0</xdr:rowOff>
    </xdr:to>
    <xdr:sp>
      <xdr:txBody>
        <a:p><a:r><a:t>Flow Hint</a:t></a:r></a:p>
      </xdr:txBody>
    </xdr:sp>
  </xdr:twoCellAnchor>
</xdr:wsDr>'''

    with ZipFile(workbook_path, "w") as zf:
        zf.writestr("xl/drawings/drawing1.xml", drawing_xml)

    parts = list_drawing_parts(workbook_path)
    assert parts == ["xl/drawings/drawing1.xml"]

    anchors = extract_drawing_anchors(workbook_path)
    assert len(anchors) == 1
    assert anchors[0]["anchor_type"] == "twoCellAnchor"
    assert anchors[0]["from"]["row"] == 9
    assert anchors[0]["to"]["col"] == 7
    assert anchors[0]["text_hints"] == ["Flow Hint"]
