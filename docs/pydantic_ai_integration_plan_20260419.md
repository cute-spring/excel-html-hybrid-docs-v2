# PydanticAI 接入建议

## 1. 文档目的

本文档用于明确：

- 当前项目是否适合使用 `pydantic-ai`
- 应该如何接入
- 接入后的边界是什么
- 哪些地方用 `pydantic-ai`，哪些地方仍然保持自有抽象

本文档只讨论接入方案，不直接修改代码。

## 2. 结论

当前项目适合引入 `pydantic-ai`，但应采用“局部使用、外层封装、结构化输出优先”的方式。

推荐定位：

- `pydantic-ai` 作为 `llm service` 的实现细节
- 不作为整个项目的架构骨架
- 不渗透到 `visual`、`report`、`scanner` 等主模块

一句话原则：

我们使用 `pydantic-ai` 来提升 LLM 增强层的类型安全和结构化输出能力，但项目仍以自己的模块边界为主。

## 3. 为什么适合当前项目

当前项目的 LLM 需求不是“开放式聊天”，而是：

- 输入是结构化证据包
- 输出是结构化增强结果
- 需要可靠 JSON / Pydantic 校验
- 需要失败回退
- 需要 mock 测试

这与 `pydantic-ai` 的优势高度一致。

它最适合的点：

- 输出可直接绑定 Pydantic 模型
- 结构化返回天然适合 `summary` / `confidence` / `suggested_mermaid`
- 便于后续做依赖注入和测试替身
- 便于把 prompt、上下文、schema 管理收敛在 `llm/` 模块里

## 4. 为什么不能把项目完全建在 PydanticAI 上

如果把整个项目改造成 `pydantic-ai` 风格的 agent 系统，会出现几个问题：

- 主流程会被 LLM 框架思维带偏
- 视觉导出层和扫描层会不必要地与模型耦合
- 后续若更换 SDK 或供应商，迁移成本会放大
- 对于当前阶段，复杂度明显高于收益

因此建议：

- 只在 `src/excel_html_converter/llm/` 内部使用 `pydantic-ai`
- 对外暴露自定义接口
- 所有业务层依旧依赖自有 `LLMClient` / `LLMService` 抽象

## 5. 推荐接入边界

## 5.1 保持自有抽象

应保留以下自有模块：

- `semantic/evidence_builder.py`
- `llm/schema.py`
- `llm/client.py`
- `llm/service.py`
- `report` 集成逻辑
- `ir` 集成逻辑

其中：

- `pydantic-ai` 只出现在 `llm/client.py` 或 `llm/service.py` 的内部实现里

## 5.2 不让 PydanticAI 泄漏到业务层

业务层不应该知道：

- `Agent(...)`
- `RunContext`
- 模型供应商的专属配置
- provider 相关异常类型

业务层只应该知道：

- 给定证据包
- 返回结构化增强结果

## 6. 推荐模块设计

建议新增以下文件：

- `src/excel_html_converter/llm/schema.py`
- `src/excel_html_converter/llm/client.py`
- `src/excel_html_converter/llm/prompts.py`
- `src/excel_html_converter/llm/service.py`
- `src/excel_html_converter/llm/config.py`

职责如下：

- `schema.py`
  - 定义输入证据模型和输出结果模型
- `client.py`
  - 定义 `LLMClient` 协议
  - 提供基于 `pydantic-ai` 的实现
- `prompts.py`
  - 定义系统提示词与任务提示词
- `service.py`
  - 组装输入、调用 client、做回退
- `config.py`
  - 管理 provider、model、timeout、启用模式等配置

## 7. 推荐调用方式

推荐调用链：

```text
evidence builder
  -> LLM service
  -> PydanticAI-backed client
  -> validated result
  -> report / IR
```

推荐做法：

- `LLMService` 负责 orchestration
- `PydanticAIClient` 只负责一次结构化推理
- `schema.py` 负责所有输入输出的强约束

## 8. 推荐接口

建议保留一个自有协议：

```python
class LLMClient(Protocol):
    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        ...
```

如果未来扩展任务类型，可再增加：

```python
class LLMClient(Protocol):
    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        ...

    def classify_region(self, evidence: RegionEvidencePacket) -> LLMEnhancementResult:
        ...
```

重点是：

- 业务层只看到 typed method
- 不看到 `pydantic-ai` API

## 9. Prompt 设计建议

Prompt 不要分散在业务逻辑里。

建议集中在 `prompts.py`，至少包含：

- flow summary system prompt
- flow summary user prompt builder
- region classification system prompt

Prompt 必须明确要求：

- 只根据给定证据推断
- 不允许编造不存在的步骤
- 不确定时输出低置信度并标记需要人工复核
- 返回严格结构化结果

## 10. Schema 设计建议

建议至少有以下 Pydantic 模型：

- `FlowEvidencePacket`
- `RegionEvidencePacket`
- `LLMEnhancementResult`
- `LLMWarning`
- `LLMNode`
- `LLMEdge`

其中输出模型必须保证：

- `summary` 必填
- `confidence` 为 `0-1`
- `needs_human_review` 必填
- `suggested_mermaid` 可空
- `warnings` 始终存在

## 11. 回退策略

即便使用 `pydantic-ai`，也必须有自有回退。

必须覆盖：

- 模型调用失败
- 返回不是合法结构
- JSON 缺字段
- 超时
- provider 不可用

统一回退结果建议：

- `summary` 为安全占位说明
- `confidence = 0.0`
- `needs_human_review = true`
- `semantic_region_type = "unknown"`

## 12. 配置建议

建议增加配置项：

```yaml
llm:
  enabled: false
  implementation: pydantic_ai
  provider: openai
  model: gpt-5.4
  timeout_seconds: 20
  mode: report_only
```

说明：

- `implementation`
  - 决定底层走 `pydantic-ai` 还是其他 client
- `mode`
  - 控制仅 report 集成还是后续页面增强

## 13. 测试建议

使用 `pydantic-ai` 后，测试仍然要围绕自有接口展开。

推荐测试层次：

- `schema` 单元测试
- `prompt` 快照测试
- `service` 回退测试
- `fake client` 集成测试

不建议：

- 在大多数测试里直接依赖真实模型

建议：

- 保留一个 `FakeLLMClient`
- 让 CI 主要跑 fake client 路径
- 真实模型只做少量手工验证

## 14. 分阶段建议

### 阶段一

- 引入 `pydantic-ai`
- 完成 `schema.py`
- 完成 `PydanticAIClient`
- 先接 report，不接 HTML

### 阶段二

- 支持 Mermaid 草稿输出
- 把结果挂到 IR

### 阶段三

- 受控注入 HTML
- 保持低置信度不展示

## 15. 最终建议

推荐采用：

- `pydantic-ai` 作为 `llm/` 模块内部实现
- 自有 `LLMClient` 协议作为对外稳定接口
- `LLMService` 统一做 orchestration 和回退

不推荐采用：

- 让业务代码直接依赖 `Agent`
- 让 `visual` 或 `report` 模块直接调用 `pydantic-ai`
- 把整个项目重构成 agent-first 架构

这条路线能兼顾：

- 结构化输出
- 工程稳定性
- 可测试性
- 后续可替换性
