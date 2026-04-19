from __future__ import annotations

import json
import os
from typing import Protocol
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .config import LLMConfig
from .schema import FlowEvidencePacket, LLMEnhancementResult


class LLMClient(Protocol):
    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        ...


def _fallback_result(evidence: FlowEvidencePacket) -> LLMEnhancementResult:
    return LLMEnhancementResult(
        task_type="flow_summary",
        summary="Model could not determine a reliable flow summary.",
        confidence=0.0,
        needs_human_review=True,
        evidence=evidence,
        warnings=["llm_call_failed"],
        semantic_region_type="unknown",
    )


class FakeLLMClient:
    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()

    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        text_blob = " ".join(evidence.texts).strip()
        summary = evidence.context_summary or text_blob or "Flow region summary"
        return LLMEnhancementResult(
            task_type="flow_summary",
            summary=summary,
            confidence=0.5 if self.config.enabled else 0.2,
            needs_human_review=False,
            evidence=evidence,
            warnings=[],
            semantic_region_type="flowchart",
            suggested_mermaid="flowchart TD\nA --> B",
        )


class OpenRouterLLMClient:
    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()

    def _resolve_api_key(self) -> str:
        if self.config.api_key_env in os.environ:
            return os.environ[self.config.api_key_env]
        raise RuntimeError(f"Missing API key in environment variable {self.config.api_key_env}")

    def _build_prompt(self, evidence: FlowEvidencePacket) -> str:
        payload = json.dumps(evidence.model_dump(), ensure_ascii=False, separators=(",", ":"))
        return (
            "Summarize this Excel flow evidence as compact JSON with keys "
            "summary,confidence,needs_human_review,semantic_region_type,suggested_mermaid,warnings.\n"
            f"EVIDENCE:{payload}"
        )

    def _extract_text(self, response_payload: dict) -> str:
        choices = response_payload.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    parts.append(item["text"])
            return "".join(parts).strip()
        return ""

    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        request_payload = {
            "model": self.config.model,
            "messages": [
                {
                    "role": "user",
                    "content": self._build_prompt(evidence),
                }
            ],
            "max_tokens": 256,
            "max_completion_tokens": 256,
            "temperature": self.config.temperature,
            "reasoning": {"effort": "minimal" if self.config.reasoning_enabled else "none"},
        }

        request = Request(
            url,
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._resolve_api_key()}",
                "HTTP-Referer": "https://openrouter.ai",
                "X-Title": "excel-html-hybrid-docs-v2",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.config.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except HTTPError:
            raise
        except Exception as exc:
            raise RuntimeError(f"OpenRouter request failed: {exc}") from exc

        content = self._extract_text(response_payload)
        parsed: dict[str, object] = {}
        if content:
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = {"summary": content}

        summary = str(parsed.get("summary") or content or "Flow region summary")
        warnings = parsed.get("warnings")
        warning_list = warnings if isinstance(warnings, list) else []
        confidence = parsed.get("confidence")
        if isinstance(confidence, (int, float)):
            confidence_value = float(confidence)
        else:
            confidence_value = 0.85 if summary else 0.0

        needs_human_review = parsed.get("needs_human_review")
        if isinstance(needs_human_review, bool):
            review_value = needs_human_review
        else:
            review_value = False

        semantic_region_type = parsed.get("semantic_region_type")
        if not isinstance(semantic_region_type, str):
            semantic_region_type = "flowchart"

        suggested_mermaid = parsed.get("suggested_mermaid")
        if not isinstance(suggested_mermaid, str):
            suggested_mermaid = None

        return LLMEnhancementResult(
            task_type="flow_summary",
            summary=summary,
            confidence=confidence_value,
            needs_human_review=review_value,
            evidence=evidence,
            warnings=[str(item) for item in warning_list],
            semantic_region_type=semantic_region_type,  # type: ignore[arg-type]
            suggested_mermaid=suggested_mermaid,
        )


def build_llm_client(config: LLMConfig | None = None) -> LLMClient:
    config = config or LLMConfig()
    if not config.enabled or config.provider in {"disabled", "fake"}:
        return FakeLLMClient(config)
    if config.provider == "openrouter":
        return OpenRouterLLMClient(config)
    raise ValueError(f"Unsupported LLM provider: {config.provider}")
