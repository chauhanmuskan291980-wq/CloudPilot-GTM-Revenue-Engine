from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingestion_job import IngestionJob
from sqlalchemy.exc import IntegrityError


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


def create_ingestion_job(
        db:Session,
        source:str,
        events:list,
        idempotency_key:str,
        request_hash:str
):
    new_job = IngestionJob(
        source_type = source,
        status = "PENDING",
        total_records = len(events),
        processed_records = 0,
        failed_records = 0,
        idempotency_key = idempotency_key,
        request_hash = request_hash
    )

    db.add(new_job)
    db.flush()

    return new_job


def get_or_create_ingestion_job(
        db:Session,
        source:str,
        events:list,
        idempotency_key: str,
        request_hash:str
):
    existing_job = find_existing_job(
        db,
        idempotency_key,
        request_hash
    )

    if existing_job is not None:
        return existing_job , True

    try:
        new_job = create_ingestion_job(
            db,
            source,
            events,
            idempotency_key,
            request_hash
        )

        # db.commit()
        # db.refresh(new_job)
        return new_job , False

    except IntegrityError:
        db.rollback()

        existing_job = find_existing_job(
            db,
            idempotency_key,
            request_hash
        )

        if existing_job is not None:
            return existing_job, True

        raise