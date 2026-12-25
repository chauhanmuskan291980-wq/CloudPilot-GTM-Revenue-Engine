import uuid
from datetime import datetime

from sqlalchemy import String , Integer , DateTime , Uuid , func
from sqlalchemy.orm import Mapped , mapped_column
from app.db.base import Base

class Company(Base):
    __tablename__ = "companies"

    id : Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    name:Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    normalized_domain : Mapped[str|None] = mapped_column(
        String(255),
        unique=True,
        nullable=True
    )

    industry:Mapped[str|None] = mapped_column(
        String(100),
        nullable=True
    )
 
    employee_count : Mapped[int|None] = mapped_column(
        Integer,
        nullable=True
    )

    funding_stage : Mapped[str|None] = mapped_column(
        String(50),
        nullable=True
    )

    created_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )