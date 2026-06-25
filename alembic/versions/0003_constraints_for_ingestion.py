"""constraints for ingestion

Revision ID: 0003_constraints_for_ingestion
Revises: 0002_stage2_domain_model
Create Date: 2026-04-27 18:30:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_constraints_for_ingestion"
down_revision: str | None = "0002_stage2_domain_model"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_city_events_source_external_id",
        "city_events",
        ["source", "external_id"],
    )
    op.create_unique_constraint(
        "uq_weather_data_city_date",
        "weather_data",
        ["city", "weather_date"],
    )
    op.create_unique_constraint(
        "uq_historical_prices_listing_date",
        "historical_prices",
        ["listing_id", "stay_date"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_historical_prices_listing_date", "historical_prices", type_="unique")
    op.drop_constraint("uq_weather_data_city_date", "weather_data", type_="unique")
    op.drop_constraint("uq_city_events_source_external_id", "city_events", type_="unique")
