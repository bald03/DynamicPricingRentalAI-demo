"""event fields enrichment

Revision ID: 0005_event_fields_enrichment
Revises: 0004_weather_enrichment_fields
Create Date: 2026-04-27 22:05:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_event_fields_enrichment"
down_revision: str | None = "0004_weather_enrichment_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("city_events", sa.Column("venue_name", sa.String(length=300), nullable=True))
    op.add_column("city_events", sa.Column("district", sa.String(length=120), nullable=True))
    op.add_column("city_events", sa.Column("popularity_score", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("city_events", "popularity_score")
    op.drop_column("city_events", "district")
    op.drop_column("city_events", "venue_name")
