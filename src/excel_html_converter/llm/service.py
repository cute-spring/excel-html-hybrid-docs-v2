from __future__ import annotations

from .client import LLMClient, _fallback_result
from .config import LLMConfig
from .schema import FlowEvidencePacket, LLMEnhancementResult


class LLMService:
    def __init__(self, client: LLMClient, config: LLMConfig | None = None) -> None:
        self.client = client
        self.config = config or LLMConfig()

    def summarize_flow_region(self, evidence: FlowEvidencePacket) -> LLMEnhancementResult:
        if not self.config.enabled:
            return _fallback_result(evidence)

        try:
            return self.client.summarize_flow_region(evidence)
        except Exception:
            return _fallback_result(evidence)
