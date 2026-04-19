from __future__ import annotations

from excel_html_converter.llm.client import FakeLLMClient
from excel_html_converter.llm.config import LLMConfig
from excel_html_converter.llm.schema import (
    FlowEvidencePacket,
    LLMEnhancementResult,
    build_flow_evidence_packet,
)
from excel_html_converter.llm.service import LLMService


def test_build_flow_evidence_packet_normalizes_flow_summary() -> None:
    flow_summary = {
        "configured_regions": [
            {
                "sheet_name": "Exam1",
                "range": "B10:H20",
                "parser": "manual_mermaid",
                "mermaid": "flowchart TD\nA[开始] --> B[输入信息]",
                "matched_anchor_count": 2,
                "anchor_text_hints": ["开始", "输入信息", "提交"],
            }
        ],
        "flow_hints": [
            {
                "anchor_type": "twoCellAnchor",
                "from": {"col": 1, "row": 9},
                "to": {"col": 7, "row": 19},
                "text_hints": ["开始", "输入信息"],
                "likely_flowchart": True,
            }
        ],
        "configured_flow_region_count": 1,
        "configured_flow_region_with_anchor_matches": 1,
        "flow_hint_count": 1,
    }

    packet = build_flow_evidence_packet(flow_summary, flow_summary["configured_regions"][0], region_index=1)

    assert packet.sheet_name == "Exam1"
    assert packet.region_id == "Exam1:B10:H20"
    assert packet.candidate_type == "manual_mermaid"
    assert packet.texts == ["开始", "输入信息", "提交"]
    assert packet.source_signals == [
        "configured_flow_region",
        "anchor_text_hints",
        "flow_hints",
        "matched_anchor_count:2",
        "merged_flow_hints:1",
    ]
    assert packet.context_summary == "Configured flow region on Exam1 B10:H20 with 2 matched drawing anchor(s)."
    assert packet.anchors[0]["matched_anchor_count"] == 2
    assert packet.anchors[0]["flow_hint_count"] == 1


def test_build_flow_evidence_packet_merges_duplicate_flow_hints() -> None:
    flow_summary = {
        "configured_regions": [
            {
                "sheet_name": "Exam1",
                "range": "B10:H20",
                "parser": "manual_mermaid",
                "mermaid": "flowchart TD\nA[开始] --> B[输入信息]",
                "matched_anchor_count": 1,
                "anchor_text_hints": ["开始"],
            }
        ],
        "flow_hints": [
            {
                "anchor_type": "twoCellAnchor",
                "from": {"col": 1, "row": 9},
                "to": {"col": 7, "row": 19},
                "text_hints": ["开始", "输入信息"],
                "likely_flowchart": True,
            },
            {
                "anchor_type": "twoCellAnchor",
                "from": {"col": 2, "row": 10},
                "to": {"col": 8, "row": 20},
                "text_hints": ["输入信息", "开始"],
                "likely_flowchart": True,
            },
        ],
        "configured_flow_region_count": 1,
        "configured_flow_region_with_anchor_matches": 1,
        "flow_hint_count": 2,
    }

    packet = build_flow_evidence_packet(flow_summary, flow_summary["configured_regions"][0], region_index=1)

    assert packet.texts == ["开始", "输入信息"]
    assert packet.source_signals == [
        "configured_flow_region",
        "anchor_text_hints",
        "flow_hints",
        "matched_anchor_count:1",
        "merged_flow_hints:1",
    ]
    assert packet.anchors[0]["flow_hint_count"] == 2
    assert len(packet.anchors[0]["merged_flow_hints"]) == 1
    assert packet.anchors[0]["merged_flow_hints"][0]["occurrence_count"] == 2
    assert packet.anchors[0]["merged_flow_hints"][0]["text_hints"] == ["开始", "输入信息"]


def test_llm_schema_serializes_with_defaults() -> None:
    packet = FlowEvidencePacket(
        sheet_name="Exam1",
        region_id="region-1",
        range="B10:H20",
        candidate_type="flow_region",
        texts=["Start", "Submit"],
        anchors=[{"text_hints": ["Start"]}],
        source_signals=["drawing_anchor"],
        context_summary="A simple approval flow",
    )

    result = LLMEnhancementResult(
        task_type="flow_summary",
        summary="A submit-review-approve workflow",
        confidence=0.82,
        needs_human_review=False,
        evidence=packet,
        warnings=["low_context"],
        semantic_region_type="flowchart",
        suggested_mermaid="flowchart TD\nA --> B",
    )

    dumped = result.model_dump()

    assert dumped["task_type"] == "flow_summary"
    assert dumped["evidence"]["sheet_name"] == "Exam1"
    assert dumped["nodes"] == []
    assert dumped["edges"] == []


def test_llm_service_falls_back_on_client_error() -> None:
    class ExplodingClient:
        def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
            raise RuntimeError("boom")

    service = LLMService(client=ExplodingClient(), config=LLMConfig(enabled=True))
    fallback = service.summarize_flow_region(
        FlowEvidencePacket(
            sheet_name="Exam1",
            region_id="region-1",
            range="B10:H20",
            candidate_type="flow_region",
            texts=[],
            anchors=[],
            source_signals=[],
            context_summary="",
        )
    )

    assert fallback.task_type == "flow_summary"
    assert fallback.needs_human_review is True
    assert fallback.confidence == 0.0
    assert fallback.warnings == ["llm_call_failed"]


def test_fake_llm_client_returns_deterministic_result() -> None:
    client = FakeLLMClient(LLMConfig(enabled=False))
    result = client.summarize_flow_region(
        FlowEvidencePacket(
            sheet_name="Exam1",
            region_id="region-1",
            range="B10:H20",
            candidate_type="flow_region",
            texts=["提交"],
            anchors=[],
            source_signals=["configured_range"],
            context_summary="提交审核流程",
        )
    )

    assert result.task_type == "flow_summary"
    assert result.semantic_region_type == "flowchart"
    assert result.needs_human_review is False
