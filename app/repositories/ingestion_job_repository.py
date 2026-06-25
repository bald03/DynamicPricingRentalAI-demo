import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingestion_job import IngestionJob


class IngestionJobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, source: str, entity_type: str) -> IngestionJob:
        job = IngestionJob(
            source=source,
            entity_type=entity_type,
            status="running",
            started_at=datetime.utcnow(),
        )
        self.db.add(job)
        self.db.flush()
        return job

    def mark_success(self, job_id: uuid.UUID, processed_count: int) -> IngestionJob | None:
        stmt = select(IngestionJob).where(IngestionJob.id == job_id)
        job = self.db.execute(stmt).scalar_one_or_none()
        if job is None:
            return None
        job.status = "success"
        job.processed_count = processed_count
        job.finished_at = datetime.utcnow()
        self.db.flush()
        return job

    def mark_failed(self, job_id: uuid.UUID, error_message: str) -> IngestionJob | None:
        stmt = select(IngestionJob).where(IngestionJob.id == job_id)
        job = self.db.execute(stmt).scalar_one_or_none()
        if job is None:
            return None
        job.status = "failed"
        job.error_message = error_message
        job.finished_at = datetime.utcnow()
        self.db.flush()
        return job
