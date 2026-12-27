from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingestion_job import IngestionJob

def find_existing_job(
        db:Session,
        idempotency_key:str,
        request_hash : str
):
    statement = select(IngestionJob).where(
        IngestionJob.idempotency_key == idempotency_key
    )

    existing_job = db.execute(statement).scalar_one_or_none()

    if existing_job is None:
        return None

    if existing_job.request_hash != request_hash:
        raise HTTPException(
            status_code=409,
            detail="Idempotency key already used with a different payload"
        )

    return existing_job
