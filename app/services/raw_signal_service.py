from sqlalchemy.orm import Session
from app.models.raw_signal import RawSignal
from app.services.event_validator import validate_event

def store_raw_events(
        db:Session,
        ingestion_job_id,
        source:str,
        events:list
):
    results = []

    for event in events:
        error_message = validate_event(event)

        raw_signal =  RawSignal(
            ingestion_job_id = ingestion_job_id,
            source = source,
            source_event_id = (
                event.get("event_id")
                if isinstance(event,dict)
                else None
            ),
            payload = event if isinstance(event,dict) else {
                "original_value" :event
            },
            processing_status = "FAILED" if error_message else "PENDING",
            error_message = error_message
        )

        db.add(raw_signal)

        results.append({
            "status":"FAILED" if error_message else "PENDING",
            "error":error_message
        })

        db.flush()
        return results