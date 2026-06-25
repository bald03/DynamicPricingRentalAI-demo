import uuid
from datetime import date, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.historical_price_repository import HistoricalPriceRepository
from app.repositories.listing_repository import ListingRepository
from app.repositories.price_recommendation_repository import PriceRecommendationRepository
from app.repositories.weather_repository import WeatherRepository
from app.schemas.rag import RagSearchRequest
from app.schemas.pricing import PricingCalculateRequest, PricingCalculateResponse
from app.services.llm_explanation_service import LLMExplanationService
from app.services.rag_service import RagService


class PricingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.listing_repository = ListingRepository(db)
        self.historical_price_repository = HistoricalPriceRepository(db)
        self.price_recommendation_repository = PriceRecommendationRepository(db)
        self.weather_repository = WeatherRepository(db)
        self.rag_service = RagService()
        self.llm_explanation_service = LLMExplanationService()

    def calculate(self, payload: PricingCalculateRequest) -> PricingCalculateResponse:
        listing = self._resolve_listing(payload)
        base_price = payload.base_price

        season_factor = self._season_factor(payload.date_from)
        weekend_factor = self._weekend_factor(payload.date_from, payload.date_to)
        district_factor = self._district_factor(payload.district or listing.district)
        occupancy_factor = self._occupancy_factor(
            listing_id=listing.id,
            date_from=payload.date_from,
            date_to=payload.date_to,
        )
        weather_factor = self._weather_factor(
            city=payload.city,
            date_from=payload.date_from,
            date_to=payload.date_to,
        )
        event_adjustment, event_signals = self._event_adjustment(payload)

        baseline_price = round(
            base_price * season_factor * weekend_factor * district_factor * occupancy_factor,
            2,
        )

        recommended_price = round(
            baseline_price * event_adjustment * weather_factor,
            2,
        )
        rag_context = self._build_rag_context(payload)
        llm_result = self.llm_explanation_service.explain_and_adjust(
            listing_context={
                "city": payload.city,
                "district": payload.district,
                "latitude": payload.latitude,
                "longitude": payload.longitude,
                "apartment_type": payload.apartment_type,
                "rooms": payload.rooms,
                "guests": payload.guests,
                "amenities": payload.amenities,
            },
            price_context={
                "base_price": base_price,
                "baseline_price": baseline_price,
                "recommended_price_before_llm": recommended_price,
                "applied_factors": {
                    "season_factor": season_factor,
                    "weekend_factor": weekend_factor,
                    "district_factor": district_factor,
                    "occupancy_factor": occupancy_factor,
                    "event_adjustment": event_adjustment,
                    "weather_factor": weather_factor,
                },
                "reasoning_factors": event_signals,
            },
            rag_context=rag_context,
        )
        if llm_result.applied:
            recommended_price = round(recommended_price * (1 + llm_result.delta_percent / 100), 2)

        price_delta_percent = round(((recommended_price / base_price) - 1) * 100, 2)

        applied_factors = {
            "season_factor": season_factor,
            "weekend_factor": weekend_factor,
            "district_factor": district_factor,
            "occupancy_factor": occupancy_factor,
            "event_adjustment": event_adjustment,
            "weather_factor": weather_factor,
        }
        top_factors = [key for key, value in applied_factors.items() if abs(value - 1.0) > 0.001]
        if not top_factors:
            top_factors = ["base_price"]

        confidence_score = self._confidence_score(occupancy_factor, event_signals["retrieved_events"])
        explanation = self._explain(applied_factors, event_signals, price_delta_percent)
        explanation_payload = self._explanation_payload(
            baseline_price=baseline_price,
            final_price=recommended_price,
            applied_factors=applied_factors,
            event_signals=event_signals,
            top_factors=top_factors,
            llm_applied=llm_result.applied,
            llm_delta_percent=llm_result.delta_percent,
            llm_confidence=llm_result.confidence,
            llm_reasoning_factors=llm_result.reasoning_factors,
        )

        self.price_recommendation_repository.create(
            listing_id=listing.id,
            date_from=payload.date_from,
            date_to=payload.date_to,
            base_price=base_price,
            recommended_price=recommended_price,
            price_delta_percent=price_delta_percent,
            confidence_score=confidence_score,
            top_factors=top_factors,
            explanation=explanation,
        )
        self.db.commit()

        return PricingCalculateResponse(
            listing_id=listing.id,
            baseline_price=baseline_price,
            recommended_price=recommended_price,
            price_delta_percent=price_delta_percent,
            applied_factors=applied_factors,
            reasoning_factors=event_signals,
            confidence_score=confidence_score,
            top_factors=top_factors,
            explanation=explanation,
            explanation_payload=explanation_payload,
            llm_applied=llm_result.applied,
            llm_delta_percent=llm_result.delta_percent,
            llm_confidence=llm_result.confidence,
            llm_reasoning_factors=llm_result.reasoning_factors,
            llm_explanation=llm_result.explanation,
        )

    def _build_rag_context(self, payload: PricingCalculateRequest) -> str:
        query = (
            f"events affecting apartment demand near {payload.district or 'city center'} in {payload.city} "
            f"for {payload.guests} guests, {payload.apartment_type}, dates {payload.date_from} to {payload.date_to}"
        )
        response = self.rag_service.search(
            RagSearchRequest(
                city=payload.city,
                query=query,
                date_from=payload.date_from - timedelta(days=2),
                date_to=payload.date_to + timedelta(days=2),
                latitude=payload.latitude,
                longitude=payload.longitude,
                radius_km=None,
                top_k=5,
            )
        )
        return "\n".join(
            f"score={item.score:.3f}; category={item.category}; date={item.event_start_at}; text={item.chunk_text}"
            for item in response.items
        )

    def _resolve_listing(self, payload: PricingCalculateRequest):
        if payload.listing_id is not None:
            listing = self.listing_repository.get_by_id(payload.listing_id)
            if listing is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
            return listing

        return self.listing_repository.create(
            city=payload.city,
            district=payload.district,
            latitude=payload.latitude,
            longitude=payload.longitude,
            apartment_type=payload.apartment_type,
            rooms=payload.rooms,
            guests=payload.guests,
            base_price=payload.base_price,
            amenities=payload.amenities,
        )

    @staticmethod
    def _season_factor(stay_start: date) -> float:
        if stay_start.month in (6, 7, 8):
            return 1.15
        if stay_start.month in (12, 1):
            return 1.1
        if stay_start.month in (11, 2):
            return 0.92
        return 1.0

    @staticmethod
    def _weekend_factor(date_from: date, date_to: date) -> float:
        weekend_nights = 0
        total_nights = max((date_to - date_from).days, 1)
        cursor = date_from
        while cursor < date_to:
            if cursor.weekday() in (4, 5):
                weekend_nights += 1
            cursor = cursor + timedelta(days=1)

        ratio = weekend_nights / total_nights
        if ratio >= 0.66:
            return 1.12
        if ratio > 0:
            return 1.06
        return 1.0

    @staticmethod
    def _district_factor(district: str | None) -> float:
        if district is None:
            return 1.0

        premium_keywords = {"center", "central", "vakhitovsky", "истор", "центр"}
        budget_keywords = {"suburb", "industrial", "окра", "пром"}
        normalized = district.lower()

        if any(keyword in normalized for keyword in premium_keywords):
            return 1.12
        if any(keyword in normalized for keyword in budget_keywords):
            return 0.93
        return 1.0

    def _occupancy_factor(self, listing_id: uuid.UUID, date_from: date, date_to: date) -> float:
        occupancy = self.historical_price_repository.average_occupancy_for_window(
            listing_id=listing_id,
            date_from=date_from,
            date_to=date_to,
        )
        if occupancy is None:
            return 1.0
        if occupancy >= 0.85:
            return 1.12
        if occupancy >= 0.7:
            return 1.07
        if occupancy <= 0.4:
            return 0.9
        return 1.0

    def _weather_factor(self, city: str, date_from: date, date_to: date) -> float:
        summary = self.weather_repository.get_window_summary(city=city, date_from=date_from, date_to=date_to)
        if summary is None:
            return 1.0

        if summary["severe_days"] > 0:
            return 0.86
        if summary["avg_precip"] is not None and summary["avg_precip"] >= 8:
            return 0.93
        if summary["avg_temp"] is not None and summary["avg_temp"] < -10:
            return 0.9
        if summary["avg_temp"] is not None and 18 <= summary["avg_temp"] <= 28:
            return 1.04
        return 1.0

    def _event_adjustment(self, payload: PricingCalculateRequest) -> tuple[float, dict[str, float | int]]:
        center_date = payload.date_from + (payload.date_to - payload.date_from) / 2
        date_from = payload.date_from - timedelta(days=2)
        date_to = payload.date_to + timedelta(days=2)
        query = (
            f"events affecting apartment demand near {payload.district or 'city center'} in {payload.city} "
            f"for {payload.guests} guests, {payload.apartment_type}, dates {payload.date_from} to {payload.date_to}"
        )
        response = self.rag_service.search(
            RagSearchRequest(
                city=payload.city,
                query=query,
                date_from=date_from,
                date_to=date_to,
                latitude=payload.latitude,
                longitude=payload.longitude,
                radius_km=None,
                top_k=7,
            )
        )

        if not response.items:
            return 1.0, {
                "retrieved_events": 0,
                "avg_relevance": 0.0,
                "avg_time_proximity": 0.0,
                "avg_distance_score": 0.0,
                "avg_popularity": 0.0,
            }

        relevance_scores = [max(0.0, item.score) for item in response.items]
        avg_relevance = sum(relevance_scores) / len(relevance_scores)

        proximity_scores: list[float] = []
        distance_scores: list[float] = []
        popularity_scores: list[float] = []

        for item in response.items:
            if item.event_start_at:
                try:
                    event_dt = datetime.fromisoformat(item.event_start_at)
                    day_diff = abs((event_dt.date() - center_date).days)
                    proximity_scores.append(max(0.0, 1.0 - (day_diff / 14)))
                except ValueError:
                    proximity_scores.append(0.3)
            else:
                proximity_scores.append(0.3)

            if (
                payload.latitude is not None
                and payload.longitude is not None
                and item.geo_lat is not None
                and item.geo_lon is not None
            ):
                dist = self._haversine_km(payload.latitude, payload.longitude, item.geo_lat, item.geo_lon)
                distance_scores.append(max(0.0, 1.0 - min(dist, 15) / 15))
            else:
                distance_scores.append(0.5)

            popularity_scores.append(item.popularity_score if item.popularity_score is not None else 0.55)

        avg_time = sum(proximity_scores) / len(proximity_scores)
        avg_distance = sum(distance_scores) / len(distance_scores)
        avg_popularity = sum(popularity_scores) / len(popularity_scores)

        demand_boost_score = (
            0.4 * min(avg_relevance / 0.2, 1.0)
            + 0.25 * avg_time
            + 0.2 * avg_distance
            + 0.15 * avg_popularity
        )
        event_adjustment = round(1.0 + min(0.18, demand_boost_score * 0.18), 3)

        return event_adjustment, {
            "retrieved_events": len(response.items),
            "avg_relevance": round(avg_relevance, 4),
            "avg_time_proximity": round(avg_time, 4),
            "avg_distance_score": round(avg_distance, 4),
            "avg_popularity": round(avg_popularity, 4),
        }

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        from math import asin, cos, radians, sin, sqrt

        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        return 6371 * c

    @staticmethod
    def _confidence_score(occupancy_factor: float, retrieved_events: int) -> float:
        score = 0.58
        if abs(occupancy_factor - 1.0) > 0.001:
            score += 0.1
        score += min(retrieved_events, 7) * 0.03
        return round(min(score, 0.9), 2)

    @staticmethod
    def _explain(
        applied_factors: dict[str, float],
        event_signals: dict[str, float | int],
        delta_percent: float,
    ) -> str:
        factors = ", ".join(f"{name}={value}" for name, value in applied_factors.items())
        return (
            "Hybrid pricing applied: baseline factors + RAG-enhanced event impact + weather adjustment. "
            "final_price = baseline_price * event_adjustment * weather_adjustment. "
            f"Delta is {delta_percent}%. Applied factors: {factors}. "
            f"Event signals: retrieved={event_signals['retrieved_events']}, "
            f"relevance={event_signals['avg_relevance']}, time_proximity={event_signals['avg_time_proximity']}, "
            f"distance_score={event_signals['avg_distance_score']}, popularity={event_signals['avg_popularity']}."
        )

    @staticmethod
    def _explanation_payload(
        baseline_price: float,
        final_price: float,
        applied_factors: dict[str, float],
        event_signals: dict[str, float | int],
        top_factors: list[str],
        llm_applied: bool,
        llm_delta_percent: float,
        llm_confidence: float | None,
        llm_reasoning_factors: list[str],
    ) -> dict[str, str | float | int | list[str]]:
        return {
            "pricing_mode": "hybrid_baseline_rag_weather_llm" if llm_applied else "hybrid_baseline_rag_weather",
            "baseline_price": baseline_price,
            "final_price": final_price,
            "event_adjustment": applied_factors.get("event_adjustment", 1.0),
            "weather_adjustment": applied_factors.get("weather_factor", 1.0),
            "retrieved_events": int(event_signals.get("retrieved_events", 0)),
            "avg_relevance": float(event_signals.get("avg_relevance", 0.0)),
            "avg_time_proximity": float(event_signals.get("avg_time_proximity", 0.0)),
            "avg_distance_score": float(event_signals.get("avg_distance_score", 0.0)),
            "avg_popularity": float(event_signals.get("avg_popularity", 0.0)),
            "llm_applied": llm_applied,
            "llm_delta_percent": llm_delta_percent,
            "llm_confidence": llm_confidence if llm_confidence is not None else 0.0,
            "llm_reasoning_factors": llm_reasoning_factors,
            "top_factors": top_factors,
        }
