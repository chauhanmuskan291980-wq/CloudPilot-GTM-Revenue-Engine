import uuid
from datetime import datetime

from sqlalchemy import String , Integer,DateTime,Uuid,func
from sqlalchemy.orm import Mapped , mapped_column

from app.db.base import Base


class IngestionJob(Base):
    __tablename__="ingestion_jobs"

    id : Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    source_type : Mapped[str] = mapped_column(
        String(30),
        default="PENDING",
        nullable=False
    )
    status : Mapped[str] = mapped_column(
        String(30),
        default="PENDING",
        nullable=False
    )
    total_records:Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    processed_records:Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    failed_records : Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    duplicate_records : Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    last_completed_batch : Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    error_message:Mapped[str|None] = mapped_column(
        String,
        nullable=True
    )
    idempotency_key : Mapped[str|None] = mapped_column(
        String(255),
        unique=True,
        nullable=True
    )
    request_hash: Mapped[str|None] = mapped_column(
        String(64),
        nullable=True
    )

    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )