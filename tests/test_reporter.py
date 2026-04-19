from pathlib import Path

from excel_html_converter.report.reporter import build_convert_report, build_scan_report, write_report


def test_write_scan_report(tmp_path: Path) -> None:
    report = build_scan_report(
        source_file="sample.xlsx",
        status="success",
        scanner_result={"sheet_count": 2},
    )
    output_path = tmp_path / "scan_report.json"
    write_report(report, output_path)

    assert output_path.exists()
    text = output_path.read_text(encoding="utf-8")
    assert '"report_type": "scan"' in text
    assert '"status": "success"' in text


def test_convert_report_includes_stable_llm_enhancements() -> None:
    report = build_convert_report(
        source_file="sample.xlsx",
        status="success",
        mode="fidelity",
        output_html_files=[],
        ir_file=None,
        assets=[],
        warnings=[],
        errors=[],
        flow_summary={},
        page_selection=[],
    )

    assert "llm_enhancements" in report
    assert report["llm_enhancements"]["enabled"] is False
    assert report["llm_enhancements"]["regions"] == []
