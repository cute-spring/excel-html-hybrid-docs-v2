# Excel-to-HTML High-Fidelity Rendering Plan

## Scope

Improve the HTML export pipeline so workbook pages preserve more of the original Excel visual structure while keeping the current CLI and report flow stable.

Primary focus for the first phase:
- render workbook layout metadata that materially affects screenshot fidelity
- keep the current exporter entrypoint intact
- add regression coverage around the next smallest visible gap

## Current Exporter Responsibilities

`src/excel_html_converter/visual/base_exporter.py` currently does too much in one place:
- opens the workbook with `openpyxl`
- validates the sheet name
- computes merged-cell spans
- maps cell values and hyperlinks into HTML
- derives inline styles directly from `openpyxl` cell objects
- emits the full HTML document shell and table markup
- filters hidden rows/columns inline

## Pain Points

- Layout and style logic are coupled to HTML string assembly, which makes targeted fidelity improvements risky.
- Only a small subset of cell formatting is rendered, and workbook-level layout data is mostly ignored.
- Hidden rows/columns are handled ad hoc rather than through a shared layout model.
- The exporter has no explicit seam for testing style extraction separately from table generation.
- The current HTML output lacks workbook-driven sizing, so real pivot-style sheets and dashboard-like sheets look flatter than Excel.

## Proposed File Boundaries

Introduce a small set of focused helpers while preserving the public `export_sheet_to_html(...)` API:

- `src/excel_html_converter/visual/workbook_layout.py`
  - extract visible row/column geometry
  - capture hidden rows, hidden columns, row heights, and column widths
  - preserve freeze pane metadata for future phased use

- `src/excel_html_converter/visual/style_map.py`
  - convert `openpyxl` cell style attributes into CSS fragments
  - isolate font, fill, alignment, and number-format decisions from HTML assembly

- `src/excel_html_converter/visual/html_writer.py`
  - assemble document shell, `<colgroup>`, table rows, and cell markup
  - consume simple data structures rather than raw workbook objects where possible

- keep `src/excel_html_converter/visual/base_exporter.py`
  - as the stable orchestration entrypoint
  - responsible for loading the workbook and wiring the helper modules together

This boundary split is intentionally small so the first phase can land without changing the CLI surface or the enhancement pipeline.

## Phased Migration Strategy

### Phase 1: Layout fidelity baseline
- add layout extraction for row heights and column widths
- emit sizing into HTML via `colgroup` and row-level style attributes
- keep hidden-row and hidden-column filtering behavior unchanged
- maintain current merged-cell and hyperlink behavior
- avoid touching navigation, accordion, or flow-region enhancers

Why this phase first:
- it addresses a large screenshot mismatch with a small implementation footprint
- it is easy to regression test on a real workbook fixture
- it creates a seam for later style/layout work without changing sheet selection or reports

### Phase 2: Style extraction cleanup
- move style-to-CSS logic into a dedicated helper module
- expand style mapping carefully for workbook cells that already appear in the real fixture
- keep unsupported formatting as a no-op rather than guessing

### Phase 3: Sheet chrome and workbook semantics
- add freeze-pane visualization if it proves useful for the target workbook set
- consider sheet-level metadata like print area, tab color, or gridline visibility only if screenshots justify it

### Phase 4: Higher-value semantic regions
- integrate richer layout replacement for navigation, grouped sections, and flow regions only after the base table renderer is stable

## Regression Risks

- Column widths may affect wrapping and therefore shift row heights in ways that change page appearance.
- Row-height extraction can expose assumptions in sheets that rely on default heights.
- A `<colgroup>` implementation could interact badly with hidden columns if hidden filtering is not preserved.
- Any style extraction refactor can accidentally change font colors, fills, or alignment if defaults are mishandled.
- The real workbook fixture contains pivot-like sheets and large data sheets, so even small changes can alter the visual balance of dense tables.

## Test Strategy

### Unit and exporter tests
- extend `tests/test_base_exporter.py` with a focused assertion for:
  - column widths rendered into HTML
  - row heights rendered into HTML
  - hidden columns still excluded
- keep the fixture workbook test in `tests/test_real_workbook_e2e.py` as a coarse regression guard

### CLI regression tests
- preserve existing `convert` tests so the HTML pipeline still writes the same files and reports
- add a targeted check on the real workbook output if a visible layout marker is needed

### Screenshot validation
- run the CLI on the real workbook fixture
- open the generated HTML with Playwright
- capture screenshots for the target sheets
- compare visually against Excel screenshots when available
- if no Excel reference screenshots exist, use the screenshot as a baseline artifact and verify the next change against the same sheet area and scroll position

### Verification cadence
- run `pytest -q` after each meaningful code change
- if the first phase changes screenshot behavior, capture browser screenshots immediately after the test passes
- do not expand the refactor until the current phase is stable

## Rollout Recommendation

- Land Phase 1 as a narrow change set: layout extraction plus tests.
- Keep the public exporter entrypoint stable.
- Defer style-module extraction until screenshot validation confirms the layout baseline is correct.
- Prefer multiple small PRs or commits over one large refactor so visual regressions stay easy to isolate.

## Success Criteria

- Real workbook HTML reflects workbook-defined column widths and row heights.
- Existing tests stay green.
- The generated screenshot for the target workbook is visibly closer to Excel, especially on dense sheets with custom geometry.
- The codebase has a clearer seam for later style/layout work.

## Phase 1 Implementation Notes

Implemented:
- added `src/excel_html_converter/visual/workbook_layout.py` for visible row/column layout extraction
- updated `src/excel_html_converter/visual/base_exporter.py` to emit `<colgroup>` geometry and row height styles
- kept hidden-row and hidden-column filtering behavior intact
- preserved hyperlinks, merged cells, and the existing enhancement pipeline

Deviation from the original split:
- the style extraction split was deferred; the first phase focused only on layout geometry because it was the smallest high-value fidelity gap on the real workbook fixture

Validation:
- `PYTHONPATH=src .venv/bin/python -m pytest -q` -> `23 passed, 1 warning`
- captured browser screenshot for `output/playwright/real-fixture/convert/html/Shipping Data.html`
- screenshot review showed better workbook-like spacing and visible row/column geometry
- no Excel reference screenshots were available in the repository, so the visual check was performed against the generated HTML only

Follow-up:
- extract cell-style to CSS mapping into a dedicated helper in the next phase
- consider a tighter workbook-width conversion once a matching Excel reference is available
