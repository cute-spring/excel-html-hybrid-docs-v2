from pathlib import Path

from typer.testing import CliRunner

from excel_html_converter.cli import app
from generate_sample_workbook import build_sample_workbook


def test_cli_scan_with_config(tmp_path: Path) -> None:
    runner = CliRunner()

    workbook_path = tmp_path / "sample_exam_workbook.xlsx"
    build_sample_workbook(workbook_path)

    config_path = tmp_path / "template.yaml"
    config_path.write_text(
        """
template_id: test-template
workbook:
  default_mode: fidelity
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
""",
        encoding="utf-8",
    )

    out_dir = tmp_path / "output"
    result = runner.invoke(
        app,
        [
            "scan",
            str(workbook_path),
            "--config",
            str(config_path),
            "--out",
            str(out_dir),
        ],
    )

    assert result.exit_code == 0, result.output
    report_path = out_dir / "scan_report.json"
    assert report_path.exists()

    report_text = report_path.read_text(encoding="utf-8")
    assert '"configured_flow_region_count"' in report_text
    assert '"page_candidate_count"' in report_text
