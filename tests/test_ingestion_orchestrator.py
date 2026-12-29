from uuid import uuid4

from sqlalchemy import delete, func, select

from app.db.session import SessionLocal
from app.models.ingestion_job import IngestionJob
from app.models.raw_signal import RawSignal
from app.services.idempotency import generate_request_hash
from app.services.ingestion_orchestrator import ingest_events


def test_ingestion_orchestrator():
    db = SessionLocal()
    job_id = None

    try:
        source = "integration_test"
        unique_id = str(uuid4())
        idempotency_key = f"test-{unique_id}"

        event = {
            "event_id": f"event-{unique_id}",
            "event_type": "funding_announcement",
            "company": "Acme"
        }

        invalid_event = {
            "event_id": f"invalid-{unique_id}"
        }

        events = [
            event,
            invalid_event,
            event  # Intentional duplicate
        ]

        request_hash = generate_request_hash({
            "source": source,
            "events": events
        })

        # First ingestion
        job, replayed = ingest_events(
            db, source, events, idempotency_key, request_hash
        )

        job_id = job.id

        assert replayed is False
        assert job.total_records == 3
        assert job.failed_records == 1
        assert job.duplicate_records == 1
        assert job.processed_records == 0

        raw_count = db.scalar(
            select(func.count())
            .select_from(RawSignal)
            .where(RawSignal.ingestion_job_id == job.id)
        )

        assert raw_count == 2

        # Retry the same request
        replay_job, replayed = ingest_events(
            db, source, events, idempotency_key, request_hash
        )

        assert replayed is True
        assert replay_job.id == job.id

        # Replay must not insert additional events.
        raw_count_after_replay = db.scalar(
            select(func.count())
            .select_from(RawSignal)
            .where(RawSignal.ingestion_job_id == job.id)
        )

        assert raw_count_after_replay == 2

    finally:
        if job_id is not None:
            db.execute(
                delete(RawSignal).where(
                    RawSignal.ingestion_job_id == job_id
                )
            )
            db.execute(
                delete(IngestionJob).where(
                    IngestionJob.id == job_id
                )
            )
            db.commit()

        db.close()