import uuid
from datetime import datetime , timedelta,timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingestion_job import IngestionJob

LEASE_DURATION_SECONDS = 60
MAX_JOB_ATTEMPTS = 3

def claim_next_job(
        db:Session,
        worker_id:str,
        job_id: uuid.UUID|None = None
):
    now = datetime.now(timezone.utc)

    statement = (
        select(IngestionJob)
        .where(
            IngestionJob.status=="PENDING",
            IngestionJob.attempt_count < MAX_JOB_ATTEMPTS
               )
        .order_by(IngestionJob.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if job_id is not None:
        statement = statement.where(IngestionJob.id == job_id)

    job = db.execute(statement).scalar_one_or_none()

    if job is None:
        db.rollback()
        return None

    job.status="PROCESSING"
    job.worker_id = worker_id
    job.attempt_count +=1
    job.started_at = now
    job.last_heartbeat_at = now
    job.lease_expires_at =(
        now + timedelta(seconds=LEASE_DURATION_SECONDS)
    )

    db.commit()
    db.refresh(job)

    return job

def renew_job_lease(
        db:Session,
        job_id:uuid.UUID,
        worker_id:str,
        claimed_attempt:int
):
    now = datetime.now(timezone.utc)

    statement = (
        select(IngestionJob)
        .where(
            IngestionJob.id == job_id,
            IngestionJob.status == "PROCESSING",
            IngestionJob.worker_id==worker_id,
            IngestionJob.attempt_count == claimed_attempt,
            IngestionJob.lease_expires_at > now
        )
        .with_for_update()
    )


    job = db.execute(statement).scalar_one_or_none()

    if job is None:
        db.rollback()
        return False

    job.last_heartbeat_at = now
    job.lease_expires_at = (
        now + timedelta(seconds=LEASE_DURATION_SECONDS)
    )

    db.commit()

    return True


def fail_exhausted_jobs(db:Session):
    now = datetime.now(timezone.utc)
    statement = (
        select(IngestionJob)
        .where(
            IngestionJob.status == "PROCESSING",
            IngestionJob.lease_expires_at <= now,
            IngestionJob.attempt_count >= MAX_JOB_ATTEMPTS
        )
        .with_for_update(skip_locked=True)
    )
    jobs = db.execute(statement).scalars().all()

    for job in jobs:
        job.status = "FAILED"
        job.error_message = "Maximum worker attempts exceeded"
        job.worker_id = None
        job.lease_expires_at = None
        job.completed_at = now

    db.commit()
    return len(jobs)

def reclaim_expired_job(
    db: Session,
    worker_id: str
):  
    fail_exhausted_jobs(db)
    now = datetime.now(timezone.utc)

    statement = (
        select(IngestionJob)
        .where(
            IngestionJob.status == "PROCESSING",
            IngestionJob.lease_expires_at <= now,
            IngestionJob.attempt_count < MAX_JOB_ATTEMPTS
        )
        .order_by(IngestionJob.lease_expires_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    job = db.execute(statement).scalar_one_or_none()

    if job is None:
        db.rollback()
        return None

    # Assign ownership to the new worker
    job.worker_id = worker_id
    job.attempt_count += 1
    job.last_heartbeat_at = now

    job.lease_expires_at=(
        now + timedelta(seconds=LEASE_DURATION_SECONDS)
    )

    db.commit()
    db.refresh(job)
    return job