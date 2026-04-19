from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from excel_html_converter.config.schema import AppDefaults


class NavLinkRule(BaseModel):
    source_cell: str
    action: str
    target_sheet: str | None = None
    label: str | None = None


class CollapseRule(BaseModel):
    rows: str
    title: str
    default_open: bool = False


class FlowRegionRule(BaseModel):
    range: str
    parser: str = "manual_mermaid"
    mermaid: str | None = None


class ImageRegionRule(BaseModel):
    range: str
    caption: str | None = None


class SheetTemplateConfig(BaseModel):
    page_id: str | None = None
    page_type: str | None = None
    title_range: str | None = None
    nav_links: list[NavLinkRule] = Field(default_factory=list)
    collapses: list[CollapseRule] = Field(default_factory=list)
    flow_regions: list[FlowRegionRule] = Field(default_factory=list)
    image_regions: list[ImageRegionRule] = Field(default_factory=list)


class WorkbookConfig(BaseModel):
    default_mode: str = "fidelity"


class HtmlConfig(BaseModel):
    include_sheet_meta: bool = True
    include_hidden_rows: bool = False
    include_hidden_columns: bool = False
    export_one_file_per_sheet: bool = True


class ReportingConfig(BaseModel):
    write_scan_report: bool = True
    write_convert_report: bool = True
    write_ir: bool = True


class TemplateConfig(BaseModel):
    template_id: str
    workbook: WorkbookConfig = Field(default_factory=WorkbookConfig)
    html: HtmlConfig = Field(default_factory=HtmlConfig)
    reporting: ReportingConfig = Field(default_factory=ReportingConfig)
    sheets: dict[str, SheetTemplateConfig] = Field(default_factory=dict)


class ConfigLoaderError(RuntimeError):
    """Raised when template configuration cannot be loaded."""


def load_template_config(path: str | Path) -> TemplateConfig:
    """Load and validate a template YAML file."""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigLoaderError(f"Config file not found: {config_path}")

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigLoaderError(f"Failed to parse YAML: {config_path}") from exc

    try:
        return TemplateConfig.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(
            f"Invalid template config: {config_path}\n{exc}"
        ) from exc


def load_template_config_as_dict(path: str | Path) -> dict[str, Any]:
    model = load_template_config(path)
    return model.model_dump()


def merge_with_app_defaults(template: TemplateConfig, defaults: AppDefaults | None = None) -> dict[str, Any]:
    """Merge template config with application defaults.

    Template values override app defaults.
    """
    base_defaults = (defaults or AppDefaults()).model_dump()
    template_data = template.model_dump()

    merged = dict(base_defaults)
    for key, value in template_data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value
    return merged
