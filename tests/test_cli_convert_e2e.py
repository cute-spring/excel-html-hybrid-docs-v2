import json
from pathlib import Path

from typer.testing import CliRunner

from excel_html_converter.cli import app
from generate_sample_workbook import build_sample_workbook


def test_cli_convert_e2e(tmp_path: Path) -> None:
    runner = CliRunner()

    workbook_path = tmp_path / "sample_exam_workbook.xlsx"
    build_sample_workbook(workbook_path)

    config_path = tmp_path / "template.yaml"
    config_path.write_text(
        """
template_id: test-template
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
  Exam1:
    page_id: page_1
    flow_regions:
      - range: "B10:H20"
        parser: manual_mermaid
        mermaid: |
          flowchart TD
          A[开始] --> B[输入信息]
          B --> C[提交]
  Exam2:
    page_id: page_2
""",
        encoding="utf-8",
    )

    out_dir = tmp_path / "output"
    result = runner.invoke(
        app,
        [
            "convert",
            str(workbook_path),
            "--config",
            str(config_path),
            "--out",
            str(out_dir),
        ],
    )

    assert result.exit_code == 0, result.output
    assert (out_dir / "convert_report.json").exists()
    assert (out_dir / "convert_ir.json").exists()
    assert (out_dir / "html" / "Exam1.html").exists()
    assert (out_dir / "html" / "Exam2.html").exists()

    convert_report = json.loads((out_dir / "convert_report.json").read_text(encoding="utf-8"))
    assert convert_report["llm_enhancements"]["region_count"] == 1
    assert convert_report["llm_enhancements"]["review_required_count"] == 0
    assert convert_report["llm_enhancements"]["regions"][0]["sheet_name"] == "Exam1"

    exam1_html = (out_dir / "html" / "Exam1.html").read_text(encoding="utf-8")
    assert "sheet-nav" in exam1_html
    assert "sheet-accordion" in exam1_html
    assert "flow-block" in exam1_html
    assert "flowchart TD" in exam1_html
