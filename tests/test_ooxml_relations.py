from pathlib import Path
from zipfile import ZipFile

from excel_html_converter.ooxml.relations import (
    map_sheet_names_to_drawing_targets,
    map_sheet_names_to_parts,
    map_worksheet_parts_to_drawing_targets,
)


def test_ooxml_relations_mapping(tmp_path: Path) -> None:
    workbook_path = tmp_path / "fake.xlsx"

    workbook_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Exam1" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>'''

    workbook_rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>'''

    worksheet_rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="drawing" Target="../drawings/drawing1.xml"/>
</Relationships>'''

    with ZipFile(workbook_path, "w") as zf:
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        zf.writestr("xl/worksheets/sheet1.xml", "<worksheet/>")
        zf.writestr("xl/worksheets/_rels/sheet1.xml.rels", worksheet_rels)

    sheet_to_part = map_sheet_names_to_parts(workbook_path)
    assert sheet_to_part["Exam1"] == "xl/worksheets/sheet1.xml"

    ws_to_drawing = map_worksheet_parts_to_drawing_targets(workbook_path)
    assert ws_to_drawing["xl/worksheets/sheet1.xml"] == ["xl/drawings/drawing1.xml"]

    sheet_to_drawing = map_sheet_names_to_drawing_targets(workbook_path)
    assert sheet_to_drawing["Exam1"] == ["xl/drawings/drawing1.xml"]
