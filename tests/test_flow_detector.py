from excel_html_converter.semantic.flow_detector import (
    detect_configured_flow_regions,
    detect_flow_hints_from_drawings,
)


def test_detect_configured_flow_regions() -> None:
    template_sheet = {
        "flow_regions": [
            {
                "range": "B10:H20",
                "parser": "manual_mermaid",
                "mermaid": "flowchart TD\nA-->B",
            }
        ]
    }
    drawing_anchors = [
        {
            "anchor_type": "twoCellAnchor",
            "from": {"col": 1, "row": 9, "colOff": 0, "rowOff": 0},
            "to": {"col": 7, "row": 19, "colOff": 0, "rowOff": 0},
            "text_hints": ["Start", "Submit"],
        }
    ]

    regions = detect_configured_flow_regions("Exam1", template_sheet, drawing_anchors)
    assert len(regions) == 1
    assert regions[0]["matched_anchor_count"] == 1
    assert "Start" in regions[0]["anchor_text_hints"]


def test_detect_flow_hints_from_drawings() -> None:
    anchors = [
        {
            "anchor_type": "twoCellAnchor",
            "from": {"col": 1, "row": 9},
            "to": {"col": 7, "row": 19},
            "text_hints": ["Start", "Approve", "Submit"],
        },
        {
            "anchor_type": "oneCellAnchor",
            "from": {"col": 0, "row": 0},
            "to": {"col": 0, "row": 0},
            "text_hints": [],
        },
    ]
    hints = detect_flow_hints_from_drawings(anchors)
    assert len(hints) == 1
    assert hints[0]["likely_flowchart"] is True
    assert "Approve" in hints[0]["text_hints"]
