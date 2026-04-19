# 02. Architecture Design

## 架构概览

采用 **混合方案**：

1. **Visual Base Layer**
   - 生成尽量接近 Excel 风格的 HTML 底板

2. **Semantic Extraction Layer**
   - 解析 workbook 结构和交互信息

3. **Enhancement Layer**
   - 替换导航、折叠区、流程图区等高价值区域

## 处理流水线

```text
input.xlsx
  -> workbook scan
  -> OOXML supplement parse
  -> visual base export
  -> semantic extraction
  -> IR build
  -> HTML enhance
  -> assets/report output
```
