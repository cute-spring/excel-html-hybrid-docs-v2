# AGENTS.md

## Project purpose

This project converts complex Excel workbooks into HTML using a hybrid strategy:

- preserve original visual style as much as possible
- extract workbook structure into an intermediate representation
- selectively replace high-value regions such as flowcharts, navigation, and collapsible groups

## Initial priorities

1. Workbook scan
2. Config loading
3. IR models
4. Base HTML export
5. Navigation extraction
6. Group/outline -> accordion
7. Configured flow region -> Mermaid
8. Per-file report generation
