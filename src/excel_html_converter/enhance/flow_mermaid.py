from __future__ import annotations

from pathlib import Path
from typing import Any


def build_mermaid_block(title: str, mermaid_text: str, source_range: str | None = None) -> str:
    safe_title = title or "流程图"
    meta = f'<div class="flow-meta">Source range: {source_range}</div>' if source_range else ""
    return (
        '<section class="flow-block">'
        f'<div class="flow-title">{safe_title}</div>'
        f'{meta}'
        '<pre class="mermaid">'
        f'{mermaid_text}'
        '</pre>'
        '</section>'
    )


def inject_mermaid_blocks(
    html_text: str,
    flow_regions: list[dict[str, Any]],
    sheet_name: str,
) -> str:
    if not flow_regions:
        return html_text

    css = (
        "<style>"
        ".flow-block { margin: 18px 0; padding: 14px; border: 1px solid #d9dee5; border-radius: 10px; background: #ffffff; }"
        ".flow-title { font-size: 16px; font-weight: 700; margin-bottom: 8px; }"
        ".flow-meta { color: #666; font-size: 12px; margin-bottom: 8px; }"
        ".mermaid { background: #fafbfc; padding: 12px; border-radius: 8px; overflow-x: auto; }"
        "</style>"
    )
    if "</head>" in html_text and ".flow-block" not in html_text:
        html_text = html_text.replace("</head>", css + "\n</head>", 1)

    blocks = []
    for idx, region in enumerate(flow_regions, start=1):
        mermaid = region.get("mermaid")
        if not mermaid:
            continue
        title = region.get("title") or f"{sheet_name} 流程图 {idx}"
        blocks.append(
            build_mermaid_block(
                title=title,
                mermaid_text=mermaid,
                source_range=region.get("range"),
            )
        )

    if not blocks:
        return html_text

    payload = '<div class="flow-blocks">' + "\n".join(blocks) + "</div>"
    marker = '<table class="sheet-table">'
    if marker in html_text:
        return html_text.replace(marker, payload + "\n" + marker, 1)
    if "<body>" in html_text:
        return html_text.replace("<body>", "<body>\n" + payload, 1)
    return payload + html_text


def enhance_flow_regions_for_sheet_html(
    html_path: str | Path,
    sheet_name: str,
    flow_regions: list[dict[str, Any]],
) -> Path:
    path = Path(html_path)
    html_text = path.read_text(encoding="utf-8")
    enhanced = inject_mermaid_blocks(
        html_text=html_text,
        flow_regions=flow_regions,
        sheet_name=sheet_name,
    )
    path.write_text(enhanced, encoding="utf-8")
    return path
