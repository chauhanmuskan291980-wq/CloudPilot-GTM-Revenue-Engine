from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import delete

from app.db.session import SessionLocal
from app.models.ingestion_job import IngestionJob
from app.services.worker_service import claim_next_job , renew_job_lease , reclaim_expired_job

from datetime import datetime , timedelta , timezone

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
            "worker-heartbeat-1",
            claimed_attempt=claimed_job.attempt_count
        )

        assert renewed is True

        db.refresh(claimed_job)

        assert claimed_job.lease_expires_at > old_lease

        # Anotherworker cannot renew this job

        wrong_worker = renew_job_lease(
            db,
            job_id,
            "worker-heartbeat-2",
            claimed_attempt=claimed_job.attempt_count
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


def test_reclaim_expired_job():
    db = SessionLocal()
    job_id = None
     

    try:
        job = IngestionJob(
            source_type = "recovery_test",
            status = "PENDING",
            total_records = 1
        )

        db.add(job)
        db.commit()
        db.refresh(job)

        job_id = job.id

        # Worker A claims the job 

        first_claim = claim_next_job(
            db,
            worker_id = "worker-A",
            job_id = job_id
        )

        assert first_claim is not None
        assert first_claim.attempt_count == 1
        token_a = first_claim.attempt_count
        # Simulate worker a crashing and its lease expiring
        first_claim.lease_expires_at=(
            datetime.now(timezone.utc) - timedelta(seconds=10)
        )
        db.commit()

        # Worker B reclaim the expired job

        recovered_job = reclaim_expired_job(
            db,
            worker_id="worker-B"
        )

        assert recovered_job is not None
        assert recovered_job.id == job_id
        assert recovered_job.worker_id == "worker-B"
        assert recovered_job.attempt_count == 2
        assert recovered_job.lease_expires_at > datetime.now(timezone.utc)

        # Worker A must no longer renew the job
        old_worker_renewal = renew_job_lease(
            db,
            job_id,
            "worker-A",
            claimed_attempt= token_a
        )
        assert old_worker_renewal is False

    finally : 
        if job_id is not None:
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()
        db.close()


def test_job_fails_after_maximum_attempts():
    db = SessionLocal()
    job_id = None

    try:
        job = IngestionJob(
            source_type = "retry_test",
            status = "PENDING",
            total_records = 1
        )

        db.add(job)
        db.commit()
        db.refresh(job)

        job_id = job.id

        # Attempt 1
        claimed = claim_next_job(
            db, "worker-A",job_id
        )

        assert claimed.attempt_count == 1

        # Attempt 2
        claimed.lease_expires_at = (
            datetime.now(timezone.utc) - timedelta(seconds=10)
        )

        db.commit()

        recovered = reclaim_expired_job(
            db,"worker-B"
        )

        assert recovered.attempt_count == 2

        # Attempt 3
        recovered.lease_expires_at=(
            datetime.now(timezone.utc) - timedelta(seconds=10)
        )

        db.commit()

        recovered = reclaim_expired_job(
            db, "worker-C"
        )

        assert recovered.attempt_count == 3

        # Third attempt expires

        recovered.lease_expires_at = (
            datetime.now(timezone.utc) - timedelta(seconds=10)
        )

        db.commit()

        # Recovery should mark it FAILED

        result = reclaim_expired_job(
            db,"worker-D"
        )

        assert result is None
        db.refresh(recovered)

        assert recovered.status=="FAILED"
        assert recovered.attempt_count == 3
        assert recovered.worker_id is None
        assert recovered.lease_expires_at is None
        assert recovered.completed_at is not None

    finally:
        if job_id is not None:
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()
        db.close()



def test_stale_worker_cannot_renew_lease():
    db = SessionLocal()
    job_id = None

    try:
        # Create a test job
        job = IngestionJob(
            source_type="stale_worker_test",
            status="PENDING",
            total_records=1,
            processed_records=0,
            failed_records=0,
            duplicate_records=0
        )

        db.add(job)
        db.commit()
        db.refresh(job)

        job_id = job.id

        # Step 1: Worker A claims the job
        worker_a = claim_next_job(
            db,
            worker_id="worker_A",
            job_id=job_id
        )

        assert worker_a is not None

        token_a = worker_a.attempt_count

        # Step 2: Simulate Worker A crashing
        worker_a.lease_expires_at = (
            datetime.now(timezone.utc)
            - timedelta(seconds=10)
        )

        db.commit()

        # Step 3: Worker B reclaims the job
        worker_b = reclaim_expired_job(
            db,
            worker_id="worker_B"
        )

        assert worker_b is not None

        token_b = worker_b.attempt_count

        assert token_a == 1
        assert token_b == 2

        # Step 4: Old Worker A tries to renew
        result_a = renew_job_lease(
            db,
            job_id,
            "worker_A",
            claimed_attempt=token_a
        )

        assert result_a is False

        # Step 5: Current Worker B renews successfully
        result_b = renew_job_lease(
            db,
            job_id,
            "worker_B",
            claimed_attempt=token_b
        )

        assert result_b is True

    finally:
        if job_id is not None:
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()

        db.close()