from datetime import date

from sqlalchemy import Integer, and_, func, select
from sqlalchemy.orm import Session

from app.models.weather_data import WeatherData


class WeatherRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert(
        self,
        city: str,
        weather_date: date,
        temperature_c: float | None,
        precipitation_mm: float | None,
        wind_speed_mps: float | None,
        weather_description: str | None,
        severe_weather_flag: bool,
        source: str,
    ) -> WeatherData:
        stmt = select(WeatherData).where(
            and_(WeatherData.city == city, WeatherData.weather_date == weather_date)
        )
        entity = self.db.execute(stmt).scalar_one_or_none()
        if entity is None:
            entity = WeatherData(
                city=city,
                weather_date=weather_date,
                temperature_c=temperature_c,
                precipitation_mm=precipitation_mm,
                wind_speed_mps=wind_speed_mps,
                weather_description=weather_description,
                severe_weather_flag=severe_weather_flag,
                source=source,
            )
            self.db.add(entity)
        else:
            entity.temperature_c = temperature_c
            entity.precipitation_mm = precipitation_mm
            entity.wind_speed_mps = wind_speed_mps
            entity.weather_description = weather_description
            entity.severe_weather_flag = severe_weather_flag
            entity.source = source
        self.db.flush()
        return entity

    def get_window_summary(self, city: str, date_from: date, date_to: date) -> dict | None:
        stmt = select(
            func.avg(WeatherData.temperature_c),
            func.avg(WeatherData.precipitation_mm),
            func.avg(WeatherData.wind_speed_mps),
            func.sum(func.cast(WeatherData.severe_weather_flag, Integer)),
            func.count(WeatherData.id),
        ).where(
            and_(
                WeatherData.city.ilike(city),
                WeatherData.weather_date >= date_from,
                WeatherData.weather_date <= date_to,
            )
        )
        avg_temp, avg_precip, avg_wind, severe_days, records_count = self.db.execute(stmt).one()
        if not records_count:
            return None
        return {
            "avg_temp": float(avg_temp) if avg_temp is not None else None,
            "avg_precip": float(avg_precip) if avg_precip is not None else None,
            "avg_wind": float(avg_wind) if avg_wind is not None else None,
            "severe_days": int(severe_days or 0),
            "records_count": int(records_count),
        }
