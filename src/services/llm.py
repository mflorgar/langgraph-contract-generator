"""LLM client with a deterministic mock fallback.

Mocks are used by default so the repo runs out of the box without API
keys. Set LLM_PROVIDER=anthropic or openai and install the matching
optional dependency to switch to a real provider.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol


class LLMProtocol(Protocol):
    def complete(self, system: str, user: str) -> str: ...


@dataclass
class MockLLM:
    """Deterministic mock: returns a stylized version of the input."""

    def complete(self, system: str, user: str) -> str:
        # Simple heuristic: wrap the user request in a formal clause.
        return (
            "Las partes acuerdan los términos descritos a continuación, "
            "en cumplimiento de la normativa vigente y en condiciones "
            "de buena fe. " + user.strip()
        )


class LLMClient:
    def __init__(self, provider: str | None = None) -> None:
        self.provider = (provider or os.getenv("LLM_PROVIDER", "mock")).lower()
        self._backend: LLMProtocol = self._build_backend()

    def _build_backend(self) -> LLMProtocol:
        if self.provider == "anthropic":
            return self._anthropic_backend()
        if self.provider == "openai":
            return self._openai_backend()
        return MockLLM()

    def _anthropic_backend(self) -> LLMProtocol:
        try:
            from langchain_anthropic import ChatAnthropic  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "langchain-anthropic no está instalado. Añade el extra opcional."
            ) from exc
        model = ChatAnthropic(model="claude-sonnet-4-5", temperature=0.2)

        class _Backend:
            def complete(self, system: str, user: str) -> str:
                resp = model.invoke([("system", system), ("user", user)])
                return resp.content if hasattr(resp, "content") else str(resp)

        return _Backend()

    def _openai_backend(self) -> LLMProtocol:
        try:
            from langchain_openai import ChatOpenAI  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "langchain-openai no está instalado. Añade el extra opcional."
            ) from exc
        model = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

        class _Backend:
            def complete(self, system: str, user: str) -> str:
                resp = model.invoke([("system", system), ("user", user)])
                return resp.content if hasattr(resp, "content") else str(resp)

        return _Backend()

    def complete(self, system: str, user: str) -> str:
        return self._backend.complete(system, user)
