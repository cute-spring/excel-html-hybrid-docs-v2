from __future__ import annotations

import os

from pydantic import BaseModel


class LLMConfig(BaseModel):
    enabled: bool = False
    model: str | None = None
    provider: str = "disabled"
    base_url: str = "https://openrouter.ai/api/v1"
    api_key_env: str = "OPENAI_API_KEY"
    timeout_seconds: float = 60.0
    reasoning_enabled: bool = True
    temperature: float = 0.2

    @classmethod
    def from_env(
        cls,
        *,
        default_provider: str = "fake",
        default_model: str | None = None,
    ) -> "LLMConfig":
        provider = os.getenv("LLM_PROVIDER", default_provider)
        enabled_env = os.getenv("LLM_ENABLED")
        if enabled_env is None:
            enabled = provider != "disabled"
        else:
            enabled = enabled_env.strip().lower() in {"1", "true", "yes", "on"}

        if default_model is None:
            default_model = "fake-llm" if provider == "fake" else "minimax/minimax-m2.5:free"

        return cls(
            enabled=enabled,
            provider=provider,
            model=os.getenv("LLM_MODEL", default_model),
            base_url=os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1"),
            api_key_env=os.getenv("LLM_API_KEY_ENV", "OPENAI_API_KEY"),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
            reasoning_enabled=os.getenv("LLM_REASONING_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"},
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
        )
