from excel_html_converter.ir.builder import build_ir_from_scan_result


def test_ir_builder_uses_page_candidates() -> None:
    scan_result = {
        "source_file": "sample.xlsx",
        "sheet_count": 2,
        "page_candidates": [{"sheet_name": "Exam1", "score": 7, "reasons": {}}],
        "sheets": [
            {
                "sheet_name": "Exam1",
                "hyperlink_count": 1,
                "hidden_row_count": 2,
                "hidden_column_count": 0,
                "merged_range_count": 4,
                "drawing_anchor_count": 1,
                "drawing_text_hints": ["Start", "Submit"],
                "hyperlinks": [{"cell": "J2", "display": "Next", "target": "#Exam2!A1", "location": None}],
            },
            {
                "sheet_name": "Data",
                "hyperlink_count": 0,
                "hidden_row_count": 0,
                "hidden_column_count": 0,
                "merged_range_count": 0,
                "drawing_anchor_count": 0,
                "drawing_text_hints": [],
                "hyperlinks": [],
            },
        ],
    }

    ir_doc = build_ir_from_scan_result(scan_result)
    assert len(ir_doc.pages) == 1
    assert ir_doc.pages[0].sheet_name == "Exam1"
    assert len(ir_doc.pages[0].navigation) == 1
