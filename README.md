# Excel to Structured HTML Converter - Docs Bundle v2

这是一套用于启动新 Python 项目的文档与脚手架文件集合，目标是：

- 在 **MacBook / Windows** 上运行
- 将复杂 Excel 工作簿转换为 HTML
- 尽量保留原始视觉风格
- 把流程图等区域替换为可动态渲染的表达
- 支持未来对数百到上千份文档进行批处理

## 当前已具备的最小闭环

- workbook scan
- page candidate detection
- OOXML drawing anchor 扫描
- template config load
- IR build
- base HTML export
- navigation enhancement
- accordion enhancement
- configured flow region -> Mermaid
- scan / convert / batch CLI
- unit tests + e2e tests

## 推荐目录

```text
excel_html_converter/
├─ pyproject.toml
├─ Makefile
├─ AGENTS.md
├─ src/
├─ configs/
├─ scripts/
├─ tests/
└─ output/
```

## 本地启动步骤

### 1. 快速设置 (推荐)

在 Mac / Linux 上，你可以使用提供的脚本一键创建虚拟环境并安装所有依赖（包括开发工具和 Playwright 浏览器）：

```bash
chmod +x scripts/setup_env.sh
./scripts/setup_env.sh
source .venv/bin/activate
```

### 2. 手动创建虚拟环境 (备选)

Mac / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .[dev,extras]
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -e .[dev,extras]
```

### 3. 运行测试

```bash
pytest
```

### 4. 生成样例 workbook

```bash
python scripts/generate_sample_workbook.py
```

### 5. 运行 scan

```bash
excel-html scan samples/input/sample_exam_workbook.xlsx --out output/scan/
```

### 6. 运行 convert

```bash
excel-html convert \
  samples/input/sample_exam_workbook.xlsx \
  --config configs/templates/exam-template-v1.yaml \
  --out output/convert/
```

## 产物说明

执行 `scan` 后通常会生成：

- `scan_report.json`
- `scan_ir.json`

执行 `convert` 后通常会生成：

- `convert_report.json`
- `convert_ir.json`
- `html/*.html`

## 版本控制

项目已配置 `.gitignore` 文件，自动忽略以下内容：
- Python 缓存与虚拟环境 (`__pycache__`, `.venv`)
- 测试与覆盖率报告 (`.pytest_cache`, `.coverage`)
- IDE 配置 (`.vscode`, `.idea`)
- 临时文件与产物 (`output/`, `*.tmp`)
- 敏感信息 (`.env`)
