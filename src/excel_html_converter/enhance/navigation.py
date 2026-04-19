from __future__ import annotations

import re
from pathlib import Path
from typing import Any

SHEET_LINK_RE = re.compile(r"^#?'?(?P<sheet>[^']+)'?![A-Z]+\d+$")


def extract_navigation_items_from_scan_sheet(sheet: dict[str, Any]) -> list[dict[str, str]]:
    """Extract simple navigation items from scanner hyperlink output.

    Supported examples:
    - #Exam2!A1
    - #'Exam 2'!A1
    """
    items: list[dict[str, str]] = []
    for link in sheet.get("hyperlinks", []):
        target = link.get("target") or link.get("location")
        if not target:
            continue

        match = SHEET_LINK_RE.match(str(target))
        if not match:
            continue

        target_sheet = match.group("sheet")
        items.append(
            {
                "label": str(link.get("display") or target_sheet),
                "target_sheet": target_sheet,
                "source_cell": str(link.get("cell") or ""),
            }
        )
    return items


def inject_navigation_html(
    html_text: str,
    sheet_name: str,
    navigation_items: list[dict[str, str]],
) -> str:
    """Inject a small nav bar after the body tag."""
    if not navigation_items:
        return html_text

    nav_links = []
    for item in navigation_items:
        href = f"{item['target_sheet']}.html"
        label = item["label"]
        nav_links.append(f'<a class="nav-link" href="{href}">{label}</a>')

    nav_html = (
        '<div class="sheet-nav">'
        f'<span class="sheet-nav-title">{sheet_name}</span>'
        + " ".join(nav_links)
        + "</div>"
    )

    css = (
        "<style>"
        ".sheet-nav { margin-bottom: 16px; padding: 10px 12px; background: #f5f7fa; border: 1px solid #d9dee5; border-radius: 8px; }"
        ".sheet-nav-title { font-weight: 700; margin-right: 12px; }"
        ".sheet-nav .nav-link { margin-right: 10px; text-decoration: none; color: #0b57d0; }"
        "</style>"
    )

    if "</head>" in html_text and ".sheet-nav" not in html_text:
        html_text = html_text.replace("</head>", css + "\n</head>", 1)

    if "<body>" in html_text:
        return html_text.replace("<body>", "<body>\n" + nav_html, 1)
    return nav_html + html_text


def enhance_navigation_for_sheet_html(
    html_path: str | Path,
    sheet: dict[str, Any],
) -> Path:
    path = Path(html_path)
    html_text = path.read_text(encoding="utf-8")
    nav_items = extract_navigation_items_from_scan_sheet(sheet)
    enhanced = inject_navigation_html(
        html_text=html_text,
        sheet_name=sheet["sheet_name"],
        navigation_items=nav_items,
    )
    path.write_text(enhanced, encoding="utf-8")
    return path
