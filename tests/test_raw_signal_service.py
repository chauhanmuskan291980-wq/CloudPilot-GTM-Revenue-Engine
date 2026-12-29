from app.db.session import SessionLocal
from app.models.ingestion_job import IngestionJob
from app.services.raw_signal_service import store_raw_events


def test_raw_event_duplicate_detection():
    db = SessionLocal()

    try:
        job = IngestionJob(
            source_type="test",
            status="PENDING",
            total_records=2,
            processed_records=0,
            failed_records=0,
            duplicate_records=0
        )

        db.add(job)
        db.flush()

        event = {
            "event_id": "test-duplicate-001",
            "event_type": "funding_announcement",
            "company": "Acme"
        }

        first_result = store_raw_events(
            db, job.id, "test_source", [event]
        )

        second_result = store_raw_events(
            db, job.id, "test_source", [event]
        )

        assert first_result[0]["status"] == "PENDING"
        assert second_result[0]["status"] == "DUPLICATE"

        db.rollback()

    finally:
        db.close()


def test_invalid_event_is_preserved_as_failed():
    db = SessionLocal()

    try:
        job = IngestionJob(
            source_type="test",
            status="PENDING",
            total_records=1,
            processed_records=0,
            failed_records=0,
            duplicate_records=0
        )

        db.add(job)
        db.flush()

        invalid_event = {
            "event_id": "test-invalid-001"
            # event_type is missing
        }

        results = store_raw_events(
            db,
            job.id,
            "test_source",
            [invalid_event]
        )

        assert results[0]["status"] == "FAILED"
        assert results[0]["error"] == "Missing or invalid event_type"

        db.rollback()

    finally:
        db.close()