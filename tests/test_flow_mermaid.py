from excel_html_converter.enhance.flow_mermaid import inject_mermaid_blocks


def test_inject_mermaid_blocks() -> None:
    html = '<html><head></head><body><table class="sheet-table"></table></body></html>'
    out = inject_mermaid_blocks(
        html_text=html,
        sheet_name="Exam1",
        flow_regions=[
            {
                "range": "B10:H20",
                "title": "Exam1 Flow",
                "mermaid": "flowchart TD\nA-->B\nB-->C",
            }
        ],
    )
    assert "flow-block" in out
    assert "Exam1 Flow" in out
    assert "flowchart TD" in out
    assert "Source range: B10:H20" in out
