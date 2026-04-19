# Excel 转 HTML 项目中的 LLM 增强实施任务清单

## 1. 文档目的

本文档是 [LLM 增强执行指南](/Users/gavinzhang/ws-ai-recharge-2026/excel-html-hybrid-docs-v2/docs/llm_enhancement_execution_guide_20260419.md) 的落地版。

目标是把“是否引入 LLM、引入到哪里”进一步细化为：

- 具体开发项
- 模块边界
- 输入输出 schema
- 实施阶段
- 验收项

本文档面向执行，不讨论泛泛方向。

## 2. 执行范围

本轮 LLM 增强只覆盖以下范围：

- 流程区摘要
- Mermaid 草稿生成
- 页面/区域语义摘要
- convert report 增强
- IR 中的增强字段扩展

本轮明确不做：

- LLM 替代 workbook 扫描
- LLM 替代 HTML 主渲染
- LLM 自动决定布局和视觉细节
- LLM 直接修改单元格内容

## 3. 总体交付目标

第一阶段可交付目标应达到：

- 对候选流程区生成稳定的结构化 LLM 摘要
- 对部分流程区生成 Mermaid 草稿
- convert report 中出现可读的 AI 增强结果
- 主 HTML 导出不被阻塞
- 低置信度输出不会污染最终页面

## 4. 模块边界

建议新增或扩展以下模块。

### 4.1 `src/excel_html_converter/llm/`

职责：

- 封装模型调用
- 构建 prompt 输入
- 处理结构化输出
- 控制超时、失败、重试、回退

建议文件：

- `src/excel_html_converter/llm/__init__.py`
- `src/excel_html_converter/llm/client.py`
- `src/excel_html_converter/llm/prompts.py`
- `src/excel_html_converter/llm/schema.py`
- `src/excel_html_converter/llm/service.py`

边界：

- 可以依赖 `semantic` 和 `scanner` 输出
- 不直接依赖 `visual` 层
- 不直接写 HTML

### 4.2 `src/excel_html_converter/semantic/`

职责：

- 继续负责规则识别
- 提供 LLM 可消费的候选区域与证据摘要

建议新增文件：

- `src/excel_html_converter/semantic/evidence_builder.py`
- `src/excel_html_converter/semantic/region_classifier.py`

边界：

- 只输出事实与规则候选
- 不负责模型调用

### 4.3 `src/excel_html_converter/ir/`

职责：

- 接收 LLM 增强结果
- 把增强字段挂到 `Page` 或 `Block.extra`

建议：

- 优先在 `Block.extra` 和 `Page` 扩展字段中承载
- 尽量避免一开始大改 IR 主结构

### 4.4 `src/excel_html_converter/report/`

职责：

- 把 LLM 摘要与候选 Mermaid 写进 `convert_report.json`

边界：

- report 先作为第一落点
- 即使 HTML 不展示，report 也应能单独消费

### 4.5 `src/excel_html_converter/enhance/`

职责：

- 后续受控地把“已确认或高置信度”的 LLM 结果注入页面

当前阶段边界：

- 不直接接 LLM
- 只消费 IR / report 中已确认的结构化结果

## 5. 开发任务清单

## 5.1 任务组 A：定义结构化 schema

### A1. 定义 LLM 证据包 schema

交付物：

- `evidence_builder.py`
- 证据包 Python 数据结构
- 单元测试

输入：

- sheet scan 结果
- drawing anchors
- flow region 配置
- 候选文本

输出建议 schema：

```json
{
  "sheet_name": "Shipping Data",
  "region_id": "Shipping Data:B10:H20",
  "range": "B10:H20",
  "candidate_type": "flow_region",
  "source_signals": {
    "has_drawing_anchors": true,
    "matched_anchor_count": 3,
    "has_text_hints": true,
    "has_hyperlinks": false
  },
  "texts": [
    {"text": "Submit", "source": "drawing_text", "anchor_index": 0},
    {"text": "Approve", "source": "drawing_text", "anchor_index": 1}
  ],
  "anchors": [
    {
      "anchor_type": "twoCellAnchor",
      "from": {"col": 1, "row": 9},
      "to": {"col": 4, "row": 11},
      "text_hints": ["Submit"]
    }
  ],
  "context_summary": {
    "sheet_dimension": "A1:Y1044",
    "nearby_headers": ["Status", "Owner"]
  }
}
```

验收：

- 证据包字段稳定
- 不包含无关 workbook 大字段
- 可被 JSON 序列化

### A2. 定义 LLM 结构化输出 schema

交付物：

- `llm/schema.py`
- Pydantic 模型
- 输出合法性校验

输出建议 schema：

```json
{
  "task_type": "flow_summary",
  "summary": "This region appears to describe a submit-review-approve workflow.",
  "confidence": 0.82,
  "needs_human_review": true,
  "evidence": [
    "Detected text hints: Submit, Review, Approve",
    "Three drawing anchors overlap the configured range"
  ],
  "warnings": [
    "Connector directions are inferred, not directly parsed"
  ],
  "semantic_region_type": "flowchart",
  "suggested_mermaid": "flowchart TD\n  A[Submit] --> B[Review]\n  B --> C[Approve]",
  "nodes": [
    {"id": "A", "label": "Submit"},
    {"id": "B", "label": "Review"},
    {"id": "C", "label": "Approve"}
  ],
  "edges": [
    {"from": "A", "to": "B", "label": null},
    {"from": "B", "to": "C", "label": null}
  ]
}
```

验收：

- 输出字段固定
- `confidence` 范围限定为 `0.0-1.0`
- `summary`、`evidence`、`needs_human_review` 必须存在
- 模型无法判断时必须允许返回 `"semantic_region_type": "unknown"`

## 5.2 任务组 B：证据构建与候选筛选

### B1. 构建流程候选区域证据包

交付物：

- `semantic/evidence_builder.py`
- 针对 flow region 的构建函数

输入：

- `scan_result`
- `flow_summary`
- `template_sheet.flow_regions`

输出：

- `list[FlowEvidencePacket]`

规则：

- 只对配置 flow region 或规则识别为 flow candidate 的区域构建
- 单个证据包大小要可控
- 文本数量需要截断

验收：

- 同一输入多次运行输出一致
- 对真实 fixture 可生成至少 1 个有效证据包

### B2. 加入触发策略

交付物：

- 候选筛选逻辑

触发条件建议：

- `matched_anchor_count > 0`
- 或 `flow_hint_count > 0`
- 或配置显式标记 `flow_regions`

验收：

- 不会对所有 sheet 全量调用 LLM
- 能排除明显普通表格页

## 5.3 任务组 C：模型调用封装

### C1. 实现 LLM Client 抽象

交付物：

- `llm/client.py`

建议接口：

```python
class LLMClient(Protocol):
    def generate_json(self, *, system_prompt: str, user_payload: dict) -> dict: ...
```

要求：

- 支持超时
- 支持失败异常
- 支持空结果
- 不把供应商逻辑泄漏到业务层

验收：

- 可替换不同模型提供方
- 上层服务不依赖具体 API SDK

### C2. 实现 Prompt 模板

交付物：

- `llm/prompts.py`

最低要求：

- 单独定义系统 prompt
- 单独定义任务 prompt
- 明确要求 JSON 输出
- 明确禁止编造缺失事实

验收：

- prompt 模板可单测快照
- 同一证据包的 prompt 构造稳定

### C3. 实现 LLM Service

交付物：

- `llm/service.py`

职责：

- 接收证据包
- 调用 client
- 校验输出 schema
- 失败时返回安全回退对象

回退对象示例：

```json
{
  "task_type": "flow_summary",
  "summary": "Model could not determine a reliable flow summary.",
  "confidence": 0.0,
  "needs_human_review": true,
  "evidence": [],
  "warnings": ["llm_call_failed"],
  "semantic_region_type": "unknown",
  "suggested_mermaid": null,
  "nodes": [],
  "edges": []
}
```

验收：

- LLM 失败不阻塞 convert 主流程
- 非法 JSON 不会直接传播到下游

## 5.4 任务组 D：IR 与 Report 集成

### D1. 把增强结果写入 convert report

交付物：

- `report/reporter.py` 扩展
- `convert_report.json` 新字段

建议新增结构：

```json
{
  "llm_enhancements": {
    "enabled": true,
    "model": "to_be_filled_by_runtime",
    "region_count": 2,
    "success_count": 1,
    "review_required_count": 1,
    "regions": [
      {
        "sheet_name": "Shipping Data",
        "range": "B10:H20",
        "summary": "A submit-review-approve workflow",
        "confidence": 0.82,
        "semantic_region_type": "flowchart",
        "suggested_mermaid": "flowchart TD ..."
      }
    ]
  }
}
```

验收：

- report 中能完整看到 LLM 结果
- 没有 LLM 结果时字段可为空但结构稳定

### D2. 把增强结果挂入 IR

交付物：

- `ir/models.py` 或 `Block.extra` 扩展
- IR builder 集成逻辑

建议最小落地方式：

- 不新增大量顶层字段
- 在目标 `Block.extra` 或 `Page` 上新增：

```json
{
  "llm": {
    "summary": "...",
    "confidence": 0.82,
    "semantic_region_type": "flowchart",
    "suggested_mermaid": "...",
    "needs_human_review": true
  }
}
```

验收：

- IR 可序列化
- 旧消费者不因新增字段报错

## 5.5 任务组 E：页面受控展示

### E1. 报告先展示，不改 HTML

这是第一阶段默认策略。

交付物：

- 仅 report 注入
- HTML 不变

验收：

- 用户可以在 report 中看到增强结果
- HTML 主导出无差异

### E2. 高置信度候选受控注入页面

这是第二阶段任务，只有在前面稳定后再做。

触发条件建议：

- `confidence >= 0.85`
- 且 `needs_human_review == false`
- 或配置显式允许

展示方式建议：

- 注入一个 AI 增强块
- 不覆盖原始表格区域
- 清楚标记为“增强结果”

验收：

- 页面增强不会替代原表格
- 低置信度结果不会自动展示

## 5.6 任务组 F：配置与开关

### F1. 新增配置项

建议在配置中增加：

```yaml
llm:
  enabled: false
  mode: report_only
  provider: openai
  model: gpt-5.4
  timeout_seconds: 20
  min_confidence_for_html: 0.85
  max_regions_per_sheet: 2
  allow_multimodal: false
```

验收：

- 默认关闭
- 打开后只影响增强分支
- 无配置时主流程保持现状

### F2. CLI 开关

建议新增：

- `--llm-enabled`
- `--llm-mode`
- `--llm-model`

验收：

- 命令行参数优先级高于默认配置
- 关闭时不发生模型调用

## 5.7 任务组 G：测试与验证

### G1. 单元测试

需要覆盖：

- evidence builder 输出
- prompt 构造
- schema 校验
- llm service 回退逻辑
- report 集成字段

验收：

- 所有关键路径都有纯单元测试

### G2. 假模型测试

需要一个 mock client，返回固定 JSON。

用途：

- 保证集成测试不依赖真实外部 API
- 稳定验证 schema 和 report 输出

验收：

- CI 中无需真实模型也能跑完主要测试

### G3. 真实 fixture 验证

针对真实 workbook fixture 至少验证：

- 有 flow candidate 时能生成证据包
- report 中能出现增强结果字段
- 低置信度路径不会报错

验收：

- `tests/fixtures/complex_real_workbook.xlsx` 可走通增强流程

### G4. 质量验收样例集

建议建立人工评审样例表，至少包含：

- 简单线性流程
- 分支流程
- 假阳性案例
- 没有图但有文本框的案例

验收维度：

- 摘要准确率
- Mermaid 草稿可读率
- 假阳性率
- 人工修正成本

## 6. 里程碑拆分

## 里程碑 1：Schema 与旁路集成

范围：

- A1
- A2
- B1
- C1
- C3
- D1
- G1
- G2

目标：

- report 中出现结构化 LLM 摘要
- HTML 不变

完成标准：

- 主流程不阻塞
- 全部测试通过
- 至少一个真实 fixture 产出增强 report

## 里程碑 2：Mermaid 候选输出

范围：

- B2
- C2
- D2
- G3
- G4

目标：

- 对流程候选区输出 Mermaid 草稿
- IR 中保存增强结果

完成标准：

- Mermaid 候选可写入 report 和 IR
- 低置信度结果可被明确标识

## 里程碑 3：受控页面展示

范围：

- E2
- F1
- F2
- 回归验证补全

目标：

- 高置信度且允许的结果注入页面增强层

完成标准：

- 页面增强是附加而非替代
- 回归截图稳定

## 7. 输入输出 Schema 建议汇总

## 7.1 证据包模型

建议名称：

- `FlowEvidencePacket`
- `RegionEvidencePacket`

最小字段：

- `sheet_name`
- `region_id`
- `range`
- `candidate_type`
- `texts`
- `anchors`
- `source_signals`
- `context_summary`

## 7.2 LLM 输出模型

建议名称：

- `LLMEnhancementResult`
- `FlowSummaryResult`

最小字段：

- `task_type`
- `summary`
- `confidence`
- `needs_human_review`
- `evidence`
- `warnings`
- `semantic_region_type`
- `suggested_mermaid`
- `nodes`
- `edges`

## 7.3 Report 集成模型

建议名称：

- `llm_enhancements`

最小字段：

- `enabled`
- `model`
- `region_count`
- `success_count`
- `review_required_count`
- `regions`

## 8. 验收项清单

每个开发项上线前都要过以下检查：

### 功能验收

- 能从规则结果构建证据包
- 能得到结构化 LLM 输出
- 输出可落到 report
- 主 convert 流程无阻塞

### 质量验收

- 假模型路径稳定
- 错误路径有回退
- 低置信度不会自动注入 HTML
- 输出含证据和置信度

### 工程验收

- 模块边界清晰
- 无供应商耦合泄漏
- 配置默认关闭
- 测试可在本地和 CI 稳定运行

## 9. 推荐开发顺序

建议严格按下面顺序做：

1. 先定义 schema
2. 再做 evidence builder
3. 再做 llm client/service
4. 先接 report，不接 HTML
5. 再补 IR
6. 最后再考虑页面展示

这个顺序的好处是：

- 最快看到结果
- 风险最低
- 任何一步停下来都能保留有效成果

## 10. 最终执行建议

如果只选一个最小可落地闭环，建议先做：

- 证据包构建
- LLM 摘要输出
- convert report 集成
- 假模型测试

这是最稳的一步，也是最容易判断 LLM 是否真的带来价值的一步。

如果这一阶段结果表现好，再继续推进 Mermaid 草稿和页面增强，节奏会更顺，也更容易把控质量。
