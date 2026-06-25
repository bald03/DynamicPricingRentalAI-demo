from __future__ import annotations

from dataclasses import dataclass

from app.core.config import settings
from app.integrations.llm_client import LLMClient


@dataclass
class LLMExplanationResult:
    applied: bool
    delta_percent: float
    confidence: float | None
    reasoning_factors: list[str]
    explanation: str | None


class LLMExplanationService:
    def __init__(self) -> None:
        self.enabled = settings.llm_provider == "llmcod" and bool(settings.llmcod_api_key)
        self.client = LLMClient() if self.enabled else None

    def explain_and_adjust(
        self,
        listing_context: dict,
        price_context: dict,
        rag_context: str,
    ) -> LLMExplanationResult:
        if not self.enabled or self.client is None:
            return LLMExplanationResult(False, 0.0, None, [], None)

        system_prompt = (
            "You are a pricing explanation assistant. "
            "Return strict JSON only. "
            "Do not invent facts. "
            "llm_delta_percent must be between -5 and 5. "
            "confidence must be between 0 and 1. "
            "reasoning_factors must be a short list of strings."
        )
        user_prompt = (
            "Listing context:\n"
            f"{listing_context}\n\n"
            "Price context:\n"
            f"{price_context}\n\n"
            "Retrieved RAG context:\n"
            f"{rag_context or 'No relevant event context found.'}\n\n"
            "Return JSON with keys: llm_delta_percent, confidence, reasoning_factors, explanation."
        )

        payload = self.client.generate_structured_json(system_prompt=system_prompt, user_prompt=user_prompt)
        delta = float(payload.get("llm_delta_percent", 0.0))
        delta = max(-5.0, min(5.0, delta))
        confidence_raw = payload.get("confidence")
        confidence = None if confidence_raw is None else max(0.0, min(1.0, float(confidence_raw)))
        reasoning_factors = payload.get("reasoning_factors") or []
        if not isinstance(reasoning_factors, list):
            reasoning_factors = []
        reasoning_factors = [str(item) for item in reasoning_factors][:8]
        explanation = payload.get("explanation")
        explanation = None if explanation is None else str(explanation)

        return LLMExplanationResult(True, delta, confidence, reasoning_factors, explanation)
