from excel_html_converter.enhance.accordions import inject_accordion_summary


def test_inject_accordion_summary() -> None:
    html = "<html><head></head><body><table class=\"sheet-table\"></table></body></html>"
    sheet = {
        "sheet_name": "Exam1",
        "hidden_row_count": 3,
        "row_groups": [{"row": 20, "outline_level": 1, "hidden": True}],
    }
    out = inject_accordion_summary(html, sheet)
    assert "sheet-accordion" in out
    assert "Hidden rows: 3" in out
