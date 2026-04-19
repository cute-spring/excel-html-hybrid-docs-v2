from pathlib import Path

from excel_html_converter.config.loader import load_template_config


def test_load_template_config(tmp_path: Path) -> None:
    config_path = tmp_path / "template.yaml"
    config_path.write_text(
        """
template_id: test-template
workbook:
  default_mode: fidelity
sheets:
  Exam1:
    page_id: page_1
    title_range: A1:H2
    collapses:
      - rows: "10:20"
        title: Details
        default_open: false
""",
        encoding="utf-8",
    )

    cfg = load_template_config(config_path)
    assert cfg.template_id == "test-template"
    assert cfg.workbook.default_mode == "fidelity"
    assert "Exam1" in cfg.sheets
    assert cfg.sheets["Exam1"].collapses[0].title == "Details"
