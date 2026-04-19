from __future__ import annotations

import json
from typing import Any

from excel_html_converter.llm.client import (
    FakeLLMClient,
    OpenRouterLLMClient,
    build_llm_client,
)
from excel_html_converter.llm.config import LLMConfig
from excel_html_converter.llm.schema import FlowEvidencePacket


def test_build_llm_client_uses_fake_by_default() -> None:
    client = build_llm_client(LLMConfig(enabled=True, provider="fake"))
    assert isinstance(client, FakeLLMClient)


def test_build_llm_client_uses_openrouter_when_configured() -> None:
    client = build_llm_client(LLMConfig(enabled=True, provider="openrouter", model="minimax/minimax-m2.5:free"))
    assert isinstance(client, OpenRouterLLMClient)


def test_openrouter_client_parses_chat_completion_response(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    class FakeResponse:
        def __init__(self, payload: dict[str, Any]) -> None:
            self._payload = payload

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(self._payload).encode("utf-8")

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = dict(request.header_items())
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "summary": "A submit-review-approve flow",
                                    "confidence": 0.91,
                                    "needs_human_review": False,
                                    "semantic_region_type": "flowchart",
                                    "suggested_mermaid": "flowchart TD\nA --> B",
                                    "warnings": ["low_context"],
                                }
                            )
                        }
                    }
                ]
            }
        )

    monkeypatch.setattr("excel_html_converter.llm.client.urlopen", fake_urlopen)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    client = OpenRouterLLMClient(
        LLMConfig(
            enabled=True,
            provider="openrouter",
            model="minimax/minimax-m2.5:free",
            base_url="https://openrouter.ai/api/v1",
            api_key_env="OPENAI_API_KEY",
            reasoning_enabled=True,
        )
    )
    result = client.summarize_flow_region(
        FlowEvidencePacket(
            sheet_name="Exam1",
            region_id="Exam1:B10:H20",
            range="B10:H20",
            candidate_type="manual_mermaid",
            texts=["开始", "提交"],
            anchors=[],
            source_signals=["configured_flow_region"],
            context_summary="Configured flow region on Exam1 B10:H20",
        )
    )

    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["payload"]["model"] == "minimax/minimax-m2.5:free"
    assert captured["payload"]["max_tokens"] == 256
    assert captured["payload"]["reasoning"]["enabled"] is True
    assert "FLOW_EVIDENCE" in captured["payload"]["messages"][0]["content"]
    assert result.summary == "A submit-review-approve flow"
    assert result.confidence == 0.91
    assert result.needs_human_review is False
    assert result.semantic_region_type == "flowchart"
    assert result.suggested_mermaid == "flowchart TD\nA --> B"
    assert result.warnings == ["low_context"]
