from pathlib import Path

from openpyxl import Workbook

from excel_html_converter.visual.base_exporter import export_sheet_to_html


def test_export_sheet_to_html(tmp_path: Path) -> None:
    workbook_path = tmp_path / "sample.xlsx"
    output_html = tmp_path / "Exam1.html"

    wb = Workbook()
    ws = wb.active
    ws.title = "Exam1"
    ws["A1"] = "Title"
    ws["B2"] = "Go"
    ws["B2"].hyperlink = "https://example.com"
    ws.merge_cells("A1:C1")
    wb.save(workbook_path)

    result = export_sheet_to_html(
        workbook_path=workbook_path,
        sheet_name="Exam1",
        output_path=output_html,
    )

    assert result.exists()
    content = result.read_text(encoding="utf-8")
    assert "<table" in content
    assert "Title" in content
    assert 'href="https://example.com"' in content
    assert 'colspan="3"' in content
    assert "background-color: #000000" not in content


def test_export_sheet_to_html_preserves_layout_geometry(tmp_path: Path) -> None:
    workbook_path = tmp_path / "geometry.xlsx"
    output_html = tmp_path / "Geometry.html"

    wb = Workbook()
    ws = wb.active
    ws.title = "Geometry"
    ws["A1"] = "Wide"
    ws["B1"] = "Hidden"
    ws["A2"] = "Tall"
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].hidden = True
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].hidden = True
    wb.save(workbook_path)

    result = export_sheet_to_html(
        workbook_path=workbook_path,
        sheet_name="Geometry",
        output_path=output_html,
    )

    assert result.exists()
    content = result.read_text(encoding="utf-8")
    assert "<colgroup>" in content
    assert '<col style="width:' in content
    assert '<tr style="height:' in content
    assert "Hidden" not in content
    assert "Tall" not in content
