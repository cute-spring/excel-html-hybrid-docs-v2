from excel_html_converter.enhance.navigation import (
    extract_navigation_items_from_scan_sheet,
    inject_navigation_html,
)


def test_extract_navigation_items_from_scan_sheet() -> None:
    sheet = {
        "sheet_name": "Exam1",
        "hyperlinks": [
            {"cell": "J2", "display": "下一题", "target": "#Exam2!A1", "location": None}
        ],
    }
    items = extract_navigation_items_from_scan_sheet(sheet)
    assert len(items) == 1
    assert items[0]["target_sheet"] == "Exam2"
    assert items[0]["label"] == "下一题"


def test_inject_navigation_html() -> None:
    html = "<html><head></head><body><table class='sheet-table'></table></body></html>"
    out = inject_navigation_html(html, "Exam1", [{"label": "下一题", "target_sheet": "Exam2", "source_cell": "J2"}])
    assert "sheet-nav" in out
    assert 'href="Exam2.html"' in out
