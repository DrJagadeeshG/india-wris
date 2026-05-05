"""AI provider abstraction backed by LiteLLM.

LiteLLM supports ~100 providers (OpenAI, Anthropic, Google Gemini, Groq,
Mistral, Together, Cohere, Bedrock, Azure, Ollama, ...) behind a single
`completion()` call. We keep the surface intentionally tiny: chat() for
free-form, json_completion() for structured output.

This module does a *lazy* import of litellm so users who don't install the
[ai] extra still get a clean error message instead of an ImportError on
package import.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from india_water_data.config import Config

logger = logging.getLogger(__name__)


class AIError(RuntimeError):
    """Raised when an AI call fails or AI is not configured."""


class AIClient:
    def __init__(self, config: Config | None = None):
        self.config = config or Config.from_env()
        try:
            import litellm  # noqa: F401
        except ImportError as exc:
            raise AIError(
                "AI features require `pip install india-water-data[ai]` "
                "(installs litellm + rapidfuzz)."
            ) from exc
        self._litellm = __import__("litellm")
        self._litellm.drop_params = True
        self._setup_credentials()

    def _setup_credentials(self) -> None:
        """Forward AI_API_KEY to the right provider-specific env var.

        LiteLLM reads provider-native env vars (OPENAI_API_KEY,
        ANTHROPIC_API_KEY, GEMINI_API_KEY, GROQ_API_KEY, etc). If the user
        sets the generic AI_API_KEY, we copy it to the right place based on
        AI_PROVIDER. If both are set, provider-native takes precedence.
        """
        if not self.config.ai_api_key or not self.config.ai_provider:
            return
        provider = self.config.ai_provider.lower()
        env_var = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "gemini": "GEMINI_API_KEY",
            "google": "GEMINI_API_KEY",
            "groq": "GROQ_API_KEY",
            "mistral": "MISTRAL_API_KEY",
            "together": "TOGETHER_API_KEY",
            "cohere": "COHERE_API_KEY",
            "azure": "AZURE_API_KEY",
        }.get(provider)
        if env_var and not os.getenv(env_var):
            os.environ[env_var] = self.config.ai_api_key

    @property
    def model(self) -> str:
        if not self.config.ai_model:
            raise AIError(
                "AI_MODEL is not set. Configure it in .env "
                "(e.g. AI_MODEL=claude-haiku-4-5-20251001)."
            )
        # LiteLLM expects "<provider>/<model>" for non-OpenAI providers.
        provider = (self.config.ai_provider or "").lower()
        model = self.config.ai_model
        if provider in {"openai", ""} or "/" in model:
            return model
        return f"{provider}/{model}"

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.0,
        max_tokens: int | None = 2048,
    ) -> str:
        """Free-form chat completion. Returns the assistant's text reply."""
        try:
            resp = self._litellm.completion(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp["choices"][0]["message"]["content"] or ""
        except Exception as exc:
            raise AIError(f"AI call failed: {exc}") from exc

    def json_completion(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.0,
    ) -> dict[str, Any]:
        """Ask the model to return JSON. Parses and returns it as a dict.

        Strips ```json fences if the model wraps the response.
        """
        messages: list[dict[str, str]] = []
        sys_msg = (
            (system + "\n\n" if system else "")
            + "Respond with ONLY valid JSON — no prose, no markdown fences."
        )
        messages.append({"role": "system", "content": sys_msg})
        messages.append({"role": "user", "content": prompt})

        text = self.chat(messages, temperature=temperature)
        text = text.strip()
        if text.startswith("```"):
            # Strip ``` or ```json fences
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:]
            text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise AIError(f"Model returned invalid JSON: {text[:200]!r}") from exc

    def test(self) -> str:
        """Smoke-test the configured provider/model. Returns the reply."""
        return self.chat(
            [{"role": "user", "content": "Reply with exactly: pong"}],
            max_tokens=10,
        )
