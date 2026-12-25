import uuid
from datetime import datetime

from sqlalchemy import(
    String,
    Text,
    DateTime,
    Uuid,
    ForeignKey,
    func
)

from sqlalchemy.orm import Mapped , mapped_column
from app.db.base import Base

class Signal(Base):
    __tablename__="signals"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    company_id: Mapped[uuid.UUID|None] = mapped_column(
        Uuid,
        ForeignKey("companies.id"),
        nullable=True
    )

    raw_signal_id:Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("raw_signals.id"),
        unique=True,
        nullable=False
    )
    signal_type : Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description : Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source_url : Mapped[str|None] = mapped_column(
        String(2048),
        nullable=True
    )

    occurred_at: Mapped[datetime|None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )