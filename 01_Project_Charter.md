# 01. Project Charter

## 项目目标

构建一个跨平台 Python 应用，将复杂 Excel 工作簿转换为 HTML，并满足：

- 尽量保留原始显示风格
- 可结构化表达 Excel 中的交互信息
- 支持将流程图区域重建为 Mermaid/SVG
- 支持批量处理
- 支持配置驱动适配不同模板

## 项目范围

### 当前范围
- 解析 `.xlsx` / `.xlsm`
- 识别 sheet、隐藏行列、合并单元格、超链接、分组
- 生成 HTML 底板
- 增强为导航 / accordion / 流程图组件
- 输出 IR JSON 和处理报告

### 暂不覆盖
- VBA 宏执行
- 100% 还原所有 shape 行为
- 回写到 Excel
