from typing import Any

import httpx

from app.core.config import settings


class OpenMeteoClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.openmeteo_base_url).rstrip("/")

    def get_daily_weather(
        self,
        latitude: float,
        longitude: float,
        date_from: str,
        date_to: str,
    ) -> dict[str, Any]:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_from,
            "end_date": date_to,
            "daily": "temperature_2m_mean,precipitation_sum,windspeed_10m_max,weathercode",
            "wind_speed_unit": "ms",
            "timezone": "auto",
        }
        with httpx.Client(timeout=30) as client:
            response = client.get(f"{self.base_url}/forecast", params=params)
            response.raise_for_status()
            return response.json()
