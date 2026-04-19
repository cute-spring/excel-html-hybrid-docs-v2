from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class FlowEvidencePacket(BaseModel):
    sheet_name: str
    region_id: str
    range: str
    candidate_type: str
    texts: list[str] = Field(default_factory=list)
    anchors: list[dict[str, Any]] = Field(default_factory=list)
    source_signals: list[str] = Field(default_factory=list)
    context_summary: str = ""


class LLMNode(BaseModel):
    id: str
    label: str


class LLMEdge(BaseModel):
    source: str
    target: str
    label: str | None = None


class LLMEnhancementResult(BaseModel):
    task_type: str
    summary: str
    confidence: float = 0.0
    needs_human_review: bool = True
    evidence: FlowEvidencePacket
    warnings: list[str] = Field(default_factory=list)
    semantic_region_type: Literal["flowchart", "table", "unknown"] = "unknown"
    suggested_mermaid: str | None = None
    nodes: list[LLMNode] = Field(default_factory=list)
    edges: list[LLMEdge] = Field(default_factory=list)


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        ordered.append(value)
    return ordered


def _merge_flow_hints(flow_hints: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, tuple[str, ...]], list[dict[str, Any]]] = {}
    ordered_keys: list[tuple[str, tuple[str, ...]]] = []

    for hint in flow_hints:
        text_hints = _dedupe_preserve_order([str(text) for text in hint.get("text_hints", []) if text])
        signature = (str(hint.get("anchor_type") or "unknown"), tuple(sorted(text_hints)))
        if signature not in grouped:
            grouped[signature] = []
            ordered_keys.append(signature)
        grouped[signature].append(hint)

    merged: list[dict[str, Any]] = []
    for anchor_type, text_signature in ordered_keys:
        hints = grouped[(anchor_type, text_signature)]
        primary = hints[0]
        merged.append(
            {
                "anchor_type": anchor_type,
                "text_hints": list(text_signature),
                "occurrence_count": len(hints),
                "likely_flowchart": any(bool(hint.get("likely_flowchart")) for hint in hints),
                "from": primary.get("from"),
                "to": primary.get("to"),
            }
        )

    return merged


def build_flow_evidence_packet(
    flow_summary: dict[str, Any],
    region: dict[str, Any],
    *,
    region_index: int = 1,
) -> FlowEvidencePacket:
    sheet_name = str(region.get("sheet_name") or flow_summary.get("sheet_name") or "")
    region_range = str(region.get("range") or "")
    region_id = f"{sheet_name}:{region_range or region_index}"
    matched_anchor_count = int(region.get("matched_anchor_count", 0) or 0)
    flow_hints = flow_summary.get("flow_hints", [])
    merged_flow_hints = _merge_flow_hints(flow_hints)
    flow_hint_texts = [
        text
        for hint in merged_flow_hints
        for text in hint.get("text_hints", [])
    ]
    anchor_text_hints = list(region.get("anchor_text_hints", []))
    texts = _dedupe_preserve_order(anchor_text_hints + flow_hint_texts)

    source_signals = ["configured_flow_region", "anchor_text_hints"]
    if flow_hints:
        source_signals.append("flow_hints")
    if matched_anchor_count:
        source_signals.append(f"matched_anchor_count:{matched_anchor_count}")
    if merged_flow_hints:
        source_signals.append(f"merged_flow_hints:{len(merged_flow_hints)}")

    anchors: list[dict[str, Any]] = [
        {
            "sheet_name": sheet_name,
            "range": region_range,
            "parser": region.get("parser", "flow_region"),
            "mermaid": region.get("mermaid"),
            "matched_anchor_count": matched_anchor_count,
            "anchor_text_hints": anchor_text_hints,
            "flow_hint_count": len(flow_hints),
            "flow_hints": flow_hints[:5],
            "merged_flow_hints": merged_flow_hints[:5],
        }
    ]

    context_bits = [
        f"Configured flow region on {sheet_name}".strip(),
        region_range,
        f"with {matched_anchor_count} matched drawing anchor(s).",
    ]
    context_summary = " ".join(bit for bit in context_bits if bit).strip()

    return FlowEvidencePacket(
        sheet_name=sheet_name,
        region_id=region_id,
        range=region_range,
        candidate_type=str(region.get("parser") or region.get("candidate_type") or "flow_region"),
        texts=texts,
        anchors=anchors,
        source_signals=source_signals,
        context_summary=context_summary,
    )
