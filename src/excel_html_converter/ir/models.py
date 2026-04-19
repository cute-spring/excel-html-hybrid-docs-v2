from typing import Any, Literal
from pydantic import BaseModel, Field

class NavigationItem(BaseModel):
    label: str
    target_page_id: str | None = None
    target_sheet: str | None = None

class WarningItem(BaseModel):
    code: str
    message: str

class Block(BaseModel):
    id: str
    type: Literal["heading", "subheading", "text", "table", "image", "accordion", "button", "navigation", "flow", "note", "warning", "raw_html"]
    text: str | None = None
    html: str | None = None
    role: str | None = None
    render: str | None = None
    content: str | None = None
    src: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

class Page(BaseModel):
    id: str
    sheet_name: str
    title: str | None = None
    navigation: list[NavigationItem] = Field(default_factory=list)
    blocks: list[Block] = Field(default_factory=list)
    warnings: list[WarningItem] = Field(default_factory=list)

class WorkbookMeta(BaseModel):
    source_file: str
    sheet_count: int
    mode: str = "fidelity"

class IRDocument(BaseModel):
    workbook: WorkbookMeta
    pages: list[Page]
