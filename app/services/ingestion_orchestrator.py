from sqlalchemy.orm import Session

from app.services.ingestion_service import get_or_create_ingestion_job
from app.services.raw_signal_service import store_raw_events

def ingest_events(
        db:Session,
        source:str,
        events:list,
        idempotency_key:str,
        request_hash:str
):
    try:
        # Find the exiting job or create a new one.
        job,replayed = get_or_create_ingestion_job(
            db=db,
            source=source,
            events=events,
            idempotency_key=idempotency_key,
            request_hash=request_hash
        )

        # If this is replay , don't insert events again.
        if replayed:
            return job,True


        # Stroe and validate raaw events,
        results = store_raw_events(
            db=db,
            ingestion_job_id=job.id,
            source=source,
            events=events
        )

        # Update ingestion counters.
        job.failed_records = sum(
            result["status"] == "FAILED"
            for result in results
        )

        job.duplicate_records = sum(
            result['status'] == "DUPLICATE"
            for result in results
        )

        # Events haven't been pricessed by a worker yet.
        job.processed_records = 0

        # Commit job and event together.
        db.commit()
        db.refresh(job)

        return job,False

    except Exception:
        db.rollback()
        raise