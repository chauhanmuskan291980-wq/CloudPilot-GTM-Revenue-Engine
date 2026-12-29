from sqlalchemy.orm import Session
from app.models.raw_signal import RawSignal
from app.services.event_validator import validate_event
from sqlalchemy.dialects.postgresql import insert

def store_raw_events(
        db:Session,
        ingestion_job_id,
        source:str,
        events:list
):
    results = []
    for event in events:
        error_message = validate_event(event)

        raw_signal_data = {
            "ingestion_job_id":ingestion_job_id,
            "source":source,
            "source_event_id":event.get("event_id"),
            "payload":event,
            "processing_status":(
                "FAILED" if error_message else "PENDING"
            ),
            "error_message":error_message
        }

        statement = (
            insert(RawSignal)
            .values(**raw_signal_data)
            .on_conflict_do_nothing(
                constraint="uq_raw_signal_source_event"
            )
            .returning(RawSignal.id)
        )

        inserted_id = db.execute(statement).scalar_one_or_none()

        if inserted_id is None:
            results.append({
                "status":"DUPLICATE",
                "error":None
            })
        else:
            results.append({
                "status":(
                    "FAILED" if error_message else "PENDING"
                ),
                "error":error_message
            })
    return results    