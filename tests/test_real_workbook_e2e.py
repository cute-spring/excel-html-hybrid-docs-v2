from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from excel_html_converter.cli import app


def test_real_workbook_scan_and_convert(tmp_path: Path) -> None:
    workbook_path = Path(__file__).resolve().parent / "fixtures" / "complex_real_workbook.xlsx"
    assert workbook_path.exists(), "real workbook fixture is missing"

    config_path = tmp_path / "real_template.yaml"
    config_path.write_text(
        """
template_id: real-complex-template
workbook:
  default_mode: fidelity
html:
  include_sheet_meta: true
  include_hidden_rows: false
  include_hidden_columns: false
  export_one_file_per_sheet: true
reporting:
  write_scan_report: true
  write_convert_report: true
  write_ir: true
sheets:
  Shipping Data:
    page_id: page_shipping
  Aanya Zhang:
    page_id: page_aanya
  Charlie Bui:
    page_id: page_charlie
  Connor Betts:
    page_id: page_connor
  Main Pivots:
    page_id: page_pivots
""",
        encoding="utf-8",
    )

    runner = CliRunner()
    scan_out = tmp_path / "scan"
    convert_out = tmp_path / "convert"

    scan_result = runner.invoke(
        app,
        [
            "scan",
            str(workbook_path),
            "--config",
            str(config_path),
            "--out",
            str(scan_out),
        ],
    )
    assert scan_result.exit_code == 0, scan_result.output

    convert_result = runner.invoke(
        app,
        [
            "convert",
            str(workbook_path),
            "--config",
            str(config_path),
            "--out",
            str(convert_out),
        ],
    )
    assert convert_result.exit_code == 0, convert_result.output

    scan_report = json.loads((scan_out / "scan_report.json").read_text(encoding="utf-8"))
    convert_report = json.loads((convert_out / "convert_report.json").read_text(encoding="utf-8"))
    convert_ir = json.loads((convert_out / "convert_ir.json").read_text(encoding="utf-8"))

    html_files = sorted((convert_out / "html").glob("*.html"))

    assert scan_report["status"] == "success"
    assert scan_report["summary"]["sheet_count"] == 5
    assert scan_report["summary"]["page_candidate_count"] == 5
    assert convert_report["status"] == "success"
    assert convert_report["summary"]["selected_page_count"] == 5
    assert convert_report["summary"]["html_file_count"] == 5
    assert len(html_files) == 5
    assert len(convert_ir["pages"]) == 5
