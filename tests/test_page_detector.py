from excel_html_converter.semantic.page_detector import detect_pages, score_sheet_as_page


def test_score_sheet_as_page() -> None:
    sheet = {
        "sheet_name": "Exam1",
        "max_row": 30,
        "max_column": 10,
        "hyperlink_count": 2,
        "merged_range_count": 4,
        "hidden_row_count": 3,
        "row_groups": [{"row": 20, "outline_level": 1, "hidden": True}],
        "sheet_state": "visible",
    }
    score = score_sheet_as_page(sheet)
    assert score >= 6


def test_detect_pages() -> None:
    scan_result = {
        "sheets": [
            {
                "sheet_name": "Exam1",
                "max_row": 30,
                "max_column": 10,
                "hyperlink_count": 2,
                "merged_range_count": 4,
                "hidden_row_count": 3,
                "row_groups": [{"row": 20, "outline_level": 1, "hidden": True}],
                "sheet_state": "visible",
            },
            {
                "sheet_name": "Data",
                "max_row": 1,
                "max_column": 1,
                "hyperlink_count": 0,
                "merged_range_count": 0,
                "hidden_row_count": 0,
                "row_groups": [],
                "sheet_state": "visible",
            },
        ]
    }

    pages = detect_pages(scan_result, threshold=3)
    assert len(pages) == 1
    assert pages[0]["sheet_name"] == "Exam1"
