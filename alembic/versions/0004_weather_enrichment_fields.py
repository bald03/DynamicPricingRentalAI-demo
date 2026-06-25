"""weather enrichment fields

Revision ID: 0004_weather_enrichment_fields
Revises: 0003_constraints_for_ingestion
Create Date: 2026-04-27 21:25:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_weather_enrichment_fields"
down_revision: str | None = "0003_constraints_for_ingestion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("weather_data", sa.Column("wind_speed_mps", sa.Float(), nullable=True))
    op.add_column("weather_data", sa.Column("weather_description", sa.String(length=120), nullable=True))
    op.add_column(
        "weather_data",
        sa.Column("severe_weather_flag", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("weather_data", "severe_weather_flag")
    op.drop_column("weather_data", "weather_description")
    op.drop_column("weather_data", "wind_speed_mps")
