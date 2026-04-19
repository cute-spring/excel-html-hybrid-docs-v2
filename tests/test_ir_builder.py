from excel_html_converter.ir.builder import build_ir_from_scan_result


def test_build_ir_from_scan_result() -> None:
    scan_result = {
        "source_file": "sample.xlsx",
        "sheet_count": 1,
        "sheets": [
            {
                "sheet_name": "Exam1",
                "hyperlink_count": 2,
                "hidden_row_count": 3,
                "hidden_column_count": 1,
                "merged_range_count": 4,
            }
        ],
    }

    ir_doc = build_ir_from_scan_result(scan_result)
    assert ir_doc.workbook.source_file == "sample.xlsx"
    assert len(ir_doc.pages) == 1
    assert ir_doc.pages[0].sheet_name == "Exam1"
    assert len(ir_doc.pages[0].blocks) >= 2
