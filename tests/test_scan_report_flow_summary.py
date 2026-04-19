from excel_html_converter.report.reporter import build_scan_report


def test_scan_report_includes_flow_summary() -> None:
    report = build_scan_report(
        source_file="sample.xlsx",
        status="success",
        scanner_result={
            "sheet_count": 2,
            "drawing_summary": {"drawing_part_count": 1, "anchor_count": 2},
            "page_candidates": [{"sheet_name": "Exam1"}],
            "flow_detection": {
                "configured_flow_region_count": 1,
                "configured_flow_region_with_anchor_matches": 1,
                "flow_hint_count": 2,
            },
        },
    )
    summary = report["summary"]
    assert summary["drawing_part_count"] == 1
    assert summary["configured_flow_region_count"] == 1
    assert summary["configured_flow_region_with_anchor_matches"] == 1
    assert summary["flow_hint_count"] == 2
