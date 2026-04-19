from pathlib import Path

from openpyxl import Workbook

from excel_html_converter.workbook.scanner import scan_workbook


def test_scan_workbook_basic(tmp_path: Path) -> None:
    workbook_path = tmp_path / "sample.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Exam1"
    ws["A1"] = "Title"
    ws.merge_cells("A1:C1")
    ws.row_dimensions[5].hidden = True
    ws.column_dimensions["D"].hidden = True
    ws["B2"].hyperlink = "#Exam1!A1"
    ws.row_dimensions[10].outline_level = 1
    wb.save(workbook_path)

    result = scan_workbook(workbook_path)
    assert result["sheet_count"] == 1
    sheet = result["sheets"][0]
    assert sheet["sheet_name"] == "Exam1"
    assert sheet["merged_range_count"] == 1
    assert sheet["hidden_row_count"] == 1
    assert sheet["hidden_column_count"] == 1
    assert sheet["hyperlink_count"] == 1
