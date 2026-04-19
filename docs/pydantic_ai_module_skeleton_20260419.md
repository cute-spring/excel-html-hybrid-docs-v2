# PydanticAI 模块骨架设计

## 1. 文档目的

本文档给出基于 `pydantic-ai` 的最小模块骨架设计，目标是帮助第一阶段实施快速开工。

这不是最终代码，只是推荐骨架。

## 2. 目录建议

```text
src/excel_html_converter/llm/
├─ __init__.py
├─ config.py
├─ schema.py
├─ prompts.py
├─ client.py
└─ service.py
```

## 3. `schema.py`

职责：

- 定义证据包模型
- 定义 LLM 输出模型

建议骨架：

```python
from __future__ import annotations

from pydantic import BaseModel, Field


class EvidenceText(BaseModel):
    text: str
    source: str
    anchor_index: int | None = None


class EvidenceAnchorPosition(BaseModel):
    col: int
    row: int
    colOff: int | None = None
    rowOff: int | None = None


class EvidenceAnchor(BaseModel):
    anchor_type: str
    from_: EvidenceAnchorPosition | None = Field(default=None, alias="from")
    to: EvidenceAnchorPosition | None = None
    text_hints: list[str] = Field(default_factory=list)


class FlowEvidencePacket(BaseModel):
    sheet_name: str
    region_id: str
    range: str
    candidate_type: str = "flow_region"
    texts: list[EvidenceText] = Field(default_factory=list)
    anchors: list[EvidenceAnchor] = Field(default_factory=list)
    source_signals: dict[str, object] = Field(default_factory=dict)
    context_summary: dict[str, object] = Field(default_factory=dict)


class LLMNode(BaseModel):
    id: str
    label: str


class LLMEdge(BaseModel):
    from_id: str = Field(alias="from")
    to_id: str = Field(alias="to")
    label: str | None = None


class LLMEnhancementResult(BaseModel):
    task_type: str
    summary: str
    confidence: float
    needs_human_review: bool
    evidence: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    semantic_region_type: str = "unknown"
    suggested_mermaid: str | None = None
    nodes: list[LLMNode] = Field(default_factory=list)
    edges: list[LLMEdge] = Field(default_factory=list)
```

## 4. `config.py`

职责：

- 统一承载 LLM 运行参数

建议骨架：

```python
from pydantic import BaseModel


class LLMConfig(BaseModel):
    enabled: bool = False
    implementation: str = "pydantic_ai"
    provider: str = "openai"
    model: str = "gpt-5.4"
    timeout_seconds: int = 20
    mode: str = "report_only"
```

## 5. `prompts.py`

职责：

- 集中管理 prompt

建议骨架：

```python
FLOW_SUMMARY_SYSTEM_PROMPT = """
You are an assistant that analyzes evidence extracted from Excel workbooks.
Only use the provided evidence.
Do not invent missing steps or connections.
Return a structured result matching the output schema.
If uncertain, lower confidence and require human review.
""".strip()


def build_flow_summary_user_prompt() -> str:
    return (
        "Analyze the provided flow-region evidence from an Excel workbook. "
        "Summarize the likely process, infer a Mermaid draft only if evidence is sufficient, "
        "and mark low-confidence cases for review."
    )
```

## 6. `client.py`

职责：

- 定义自有协议
- 提供 `pydantic-ai` 实现

建议骨架：

```python
from __future__ import annotations

from typing import Protocol

from .config import LLMConfig
from .schema import FlowEvidencePacket, LLMEnhancementResult


class LLMClient(Protocol):
    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        ...


class PydanticAIClient:
    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        # 内部使用 pydantic-ai Agent / model binding
        # 对外只暴露结构化结果
        raise NotImplementedError
```

## 7. `service.py`

职责：

- 编排调用
- 处理回退
- 隔离上层业务

建议骨架：

```python
from __future__ import annotations

from .client import LLMClient
from .schema import FlowEvidencePacket, LLMEnhancementResult


class LLMService:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        try:
            return self.client.summarize_flow_region(evidence)
        except Exception:
            return LLMEnhancementResult(
                task_type="flow_summary",
                summary="Model could not determine a reliable flow summary.",
                confidence=0.0,
                needs_human_review=True,
                warnings=["llm_call_failed"],
                semantic_region_type="unknown",
            )
```

## 8. `__init__.py`

建议导出：

```python
from .config import LLMConfig
from .schema import FlowEvidencePacket, LLMEnhancementResult
from .client import LLMClient, PydanticAIClient
from .service import LLMService
```

## 9. 与现有模块的连接点

### 9.1 `semantic/evidence_builder.py`

负责把：

- drawing anchors
- flow summary
- sheet scan 结果

转换为：

- `FlowEvidencePacket`

### 9.2 `cli.py`

推荐第一阶段只在 `convert` 命令中增加旁路调用：

```text
scan_workbook
  -> build flow summary
  -> build evidence packets
  -> llm service summarize
  -> write convert report
```

第一阶段不建议直接动 HTML enhancer。

### 9.3 `report/reporter.py`

消费：

- `list[LLMEnhancementResult]`

写入：

- `convert_report.json["llm_enhancements"]`

## 10. PydanticAI 的使用建议

在 `PydanticAIClient` 内部推荐做法：

- 为单一任务定义单一 agent
- `output_type` 绑定到 `LLMEnhancementResult`
- 用依赖注入传递 config 或额外上下文
- 控制 prompt 简洁稳定

不建议：

- 一个 agent 同时承担摘要、分类、Mermaid 生成、审查等全部任务
- 让外部业务层直接操作 agent

## 11. Fake Client 骨架

建议同时提供：

```python
class FakeLLMClient:
    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        return LLMEnhancementResult(
            task_type="flow_summary",
            summary=f"Fake summary for {evidence.region_id}",
            confidence=0.75,
            needs_human_review=True,
            evidence=["fake-evidence"],
            semantic_region_type="flowchart",
        )
```

用途：

- 集成测试
- report 验证
- 不依赖真实模型的本地开发

## 12. 第一阶段最小开工范围

如果按最小闭环开工，建议只实现：

- `schema.py`
- `config.py`
- `client.py` 中的协议和 fake client
- `service.py`
- `report` 集成

然后再补：

- `pydantic-ai` 真正 client
- Mermaid 草稿
- IR 集成

这样推进最稳，也最容易验证价值。
