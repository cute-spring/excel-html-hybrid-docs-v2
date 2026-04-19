from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class WorkbookDefaults(BaseModel):
    default_mode: str = "fidelity"
    include_hidden: bool = False


class HtmlDefaults(BaseModel):
    include_sheet_meta: bool = True
    include_hidden_rows: bool = False
    include_hidden_columns: bool = False
    export_one_file_per_sheet: bool = True


class ReportingDefaults(BaseModel):
    write_scan_report: bool = True
    write_convert_report: bool = True
    write_ir: bool = True


class AppDefaults(BaseModel):
    workbook: WorkbookDefaults = Field(default_factory=WorkbookDefaults)
    html: HtmlDefaults = Field(default_factory=HtmlDefaults)
    reporting: ReportingDefaults = Field(default_factory=ReportingDefaults)


def defaults_to_dict(defaults: AppDefaults | None = None) -> dict[str, Any]:
    data = defaults or AppDefaults()
    return data.model_dump()
