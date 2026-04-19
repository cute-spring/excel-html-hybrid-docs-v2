from __future__ import annotations

from excel_html_converter.config.schema import AppDefaults

DEFAULTS = AppDefaults()

DEFAULT_TEMPLATE_YAML = """template_id: default-template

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
"""
