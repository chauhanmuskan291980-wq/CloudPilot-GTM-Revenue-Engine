from pydantic import BaseModel, Field
from typing import Any
from uuid import UUID


class IngestionRequest(BaseModel):
    source: str = Field(min_length=1, max_length=30)
    events: list[dict[str, Any]] = Field(min_length=1)


class IngestionJobResponse(BaseModel):
    job_id: UUID
    status: str
    total_records: int
    processed_records: int
    failed_records: int
    duplicate_records: int
    replayed: bool