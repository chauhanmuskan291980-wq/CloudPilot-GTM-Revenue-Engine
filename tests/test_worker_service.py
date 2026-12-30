from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import delete

from app.db.session import SessionLocal
from app.models.ingestion_job import IngestionJob
from app.services.worker_service import claim_next_job , renew_job_lease

def test_claim_next_job():
    db = SessionLocal()
    job_id = None

    try:
        job = IngestionJob(
            source_type = "worker_test",
            status="PENDING",
            total_records = 1,
            processed_records = 0,
            failed_records = 0,
            duplicate_records = 0
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        job_id = job.id

        # First worker claims the job 
        claimed_job = claim_next_job(
            db,
            worker_id="worker-test-1",
            job_id=job_id
        )

        assert claimed_job is not None
        assert claimed_job.status == "PROCESSING"
        assert claimed_job.worker_id == "worker-test-1"
        assert claimed_job.attempt_count == 1

        assert claimed_job.started_at is not None
        assert claimed_job.last_heartbeat_at is not None
        assert claimed_job.lease_expires_at is not None

        now = datetime.now(timezone.utc)

        remaining_seconds = (
            claimed_job.lease_expires_at - now).total_seconds()

        assert 0<remaining_seconds<60

        # Second worker must not claim the same job 

        second_claim = claim_next_job(
            db,
            worker_id="worker-test-2",
            job_id=job_id
        )

        assert second_claim is None

    finally:
        if job_id is not None:
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()

        db.close()



def test_rebew_job_lease():
    db = SessionLocal()
    job_id = None

    try:
        job = IngestionJob(
            source_type = "heartbeat_test",
            status = "PENDING",
            total_records = 1
        )

        db.add(job)
        db.commit()
        db.refresh(job)
        job_id = job.id

        claimed_job = claim_next_job(
            db, 
            worker_id="worker-heartbeat-1",
            job_id = job_id
        )

        assert claimed_job is not None


        old_lease = claimed_job.lease_expires_at

        renewed = renew_job_lease(
            db,
            job_id,
            "worker-heartbeat-1"
        )

        assert renewed is True

        db.refresh(claimed_job)

        assert claimed_job.lease_expires_at > old_lease

        # Anotherworker cannot renew this job

        wrong_worker = renew_job_lease(
            db,
            job_id,
            "worker-heartbeat-2"
        )

        assert wrong_worker is False

    finally:
        if job_id is not None:
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()
        db.close()