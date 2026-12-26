import uuid
from datetime import datetime
from sqlalchemy import(
    String,
    DateTime,
    Uuid,
    ForeignKey,
    JSON,
    func
)

from sqlalchemy.orm import Mapped,mapped_column
from app.db.base import Base


from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import UniqueConstraint


class RawSignal(Base):
    __tablename__ = "raw_signals"


    __table_args__ = (
        UniqueConstraint(
            "source",
            "source_event_id",
            name="uq_raw_signal_source_event"
        ),
    )
    id : Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    ingestion_job_id : Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("ingestion_jobs.id"),
        nullable=False
    )

    source:Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    source_event_id : Mapped[str|None] = mapped_column(
        String(255),
        nullable=True
    )

    payload : Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    processing_status : Mapped[str] = mapped_column(
        String(30),
        default="PENDING",
        nullable=False
    )
    error_message : Mapped[str|None] = mapped_column(
        String,
        nullable=True
    )
    received_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )