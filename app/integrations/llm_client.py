from __future__ import annotations

import json

from openai import OpenAI

from app.core.config import settings


class LLMClient:
    def __init__(self) -> None:
        if settings.llm_provider != "llmcod":
            raise ValueError("Unsupported or disabled LLM provider")
        if not settings.llmcod_api_key:
            raise ValueError("LLMCOD_API_KEY is required")

        self.model = settings.llmcod_model
        self.client = OpenAI(api_key=settings.llmcod_api_key, base_url=settings.llmcod_base_url)

    def generate_structured_json(self, system_prompt: str, user_prompt: str) -> dict:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)
