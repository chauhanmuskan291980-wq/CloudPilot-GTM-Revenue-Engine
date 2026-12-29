from fastapi import APIRouter , Depends , Header
from sqlalchemy.orm import Session

from app.db.session  import get_db
from app.schemas.ingestion import (
    IngestionRequest,
    IngestionJobResponse
)

from app.services.idempotency import generate_request_hash
from app.services.ingestion_orchestrator import ingest_events

router = APIRouter(
    prefix="/api/v1/ingestion",
    tags=["Ingestion"]
)

@router.post("/jobs",response_model=IngestionJobResponse)
def create_ingestion(
    request:IngestionRequest,
    idempotency_key : str = Header(
        ...,
        alias="Idempotency-Key"
    ),
    db: Session = Depends(get_db)
):
    payload = request.model_dump(mode = "json")
    request_hash = generate_request_hash(payload)
    job , replayed = ingest_events(
        db = db,
        source = request.source,
        events = request.events,
        idempotency_key=idempotency_key,
        request_hash = request_hash
    )

    return IngestionJobResponse(
        job_id=job.id,
        status = job.status,
        total_records = job.total_records,
        processed_records=job.processed_records,
        failed_records=job.failed_records,
        duplicate_records=job.duplicate_records,
        replayed=replayed
    )