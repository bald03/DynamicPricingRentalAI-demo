from __future__ import annotations

from typing import Any

from huggingface_hub import InferenceClient

from app.core.config import settings


class HFEmbeddingClient:
    def __init__(self) -> None:
        if not settings.hf_api_token:
            raise ValueError("HF_API_TOKEN is required for Hugging Face API embeddings")
        self.model_id = settings.hf_embedding_model_id
        self.client = InferenceClient(provider="hf-inference", api_key=settings.hf_api_token)

    def embed(self, text: str) -> list[float]:
        raw = self.client.feature_extraction(text, model=self.model_id)
        vector = self._to_sentence_embedding(raw)
        if not vector:
            raise ValueError("HF embedding returned empty vector")
        return vector

    def _to_sentence_embedding(self, raw: Any) -> list[float]:
        if hasattr(raw, "tolist"):
            raw = raw.tolist()

        if isinstance(raw, list) and raw and isinstance(raw[0], (int, float)):
            return [float(x) for x in raw]
        if isinstance(raw, list) and raw and isinstance(raw[0], list):
            token_vectors = raw
            dims = len(token_vectors[0])
            sums = [0.0] * dims
            count = 0
            for token in token_vectors:
                if len(token) != dims:
                    continue
                for idx, value in enumerate(token):
                    sums[idx] += float(value)
                count += 1
            if count == 0:
                return []
            return [value / count for value in sums]
        raise ValueError(
            f"Unexpected Hugging Face embedding response format for model '{self.model_id}': {type(raw)}"
        )
