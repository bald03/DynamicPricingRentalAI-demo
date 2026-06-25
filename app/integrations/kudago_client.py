from typing import Any

import httpx

from app.core.config import settings


class KudaGoClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.kudago_base_url).rstrip("/")

    def get_locations(self, lang: str = "ru") -> list[dict[str, Any]]:
        with httpx.Client(timeout=20) as client:
            response = client.get(f"{self.base_url}/locations/", params={"lang": lang})
            response.raise_for_status()
            return response.json()

    def get_events(
        self,
        location: str,
        page: int = 1,
        page_size: int = 100,
        actual_since: int | None = None,
        categories: list[str] | None = None,
    ) -> dict[str, Any]:
        params = {
            "location": location,
            "page": page,
            "page_size": page_size,
            "fields": "id,title,description,dates,place,categories,site_url",
        }
        if actual_since is not None:
            params["actual_since"] = actual_since
        if categories:
            params["categories"] = ",".join(categories)

        with httpx.Client(timeout=30) as client:
            response = client.get(f"{self.base_url}/events/", params=params)
            response.raise_for_status()
            return response.json()
