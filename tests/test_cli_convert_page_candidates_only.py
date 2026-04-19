from pathlib import Path

from openpyxl import Workbook
from typer.testing import CliRunner

from excel_html_converter.cli import app


def test_cli_convert_prefers_page_candidates(tmp_path: Path) -> None:
    runner = CliRunner()

    workbook_path = tmp_path / "sample.xlsx"
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Exam1"
    ws1["A1"] = "Title"
    ws1.merge_cells("A1:C1")
    ws1["J2"] = "Next"
    ws1["J2"].hyperlink = "#Data!A1"
    ws1.row_dimensions[5].hidden = True
    ws1.row_dimensions[10].outline_level = 1

    ws2 = wb.create_sheet("Data")
    ws2["A1"] = "x"
    wb.save(workbook_path)

    config_path = tmp_path / "template.yaml"
    config_path.write_text(
        """
template_id: test-template
workbook:
  default_mode: fidelity
sheets:
  Exam1:
    page_id: page_1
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
    assert (out_dir / "html" / "Exam1.html").exists()
    assert not (out_dir / "html" / "Data.html").exists()

    report_text = (out_dir / "convert_report.json").read_text(encoding="utf-8")
    assert '"selected_page_count": 1' in report_text
    assert '"Exam1"' in report_text
