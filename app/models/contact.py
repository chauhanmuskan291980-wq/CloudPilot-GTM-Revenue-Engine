import uuid
from datetime import datetime
from sqlalchemy import String,DateTime,Uuid, ForeignKey,func
from sqlalchemy.orm import Mapped,mapped_column
from app.db.base  import Base

class Contact(Base):
    __tablename__ = "contacts"
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )
    full_name: Mapped[str] = mapped_column(
    String(255),
    nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        String(255),
        nullable=False
    )
    job_title : Mapped[str|None] = mapped_column(
        String(255),
        nullable=True
    )
    email:Mapped[str|None] = mapped_column(
        String(320),
        nullable=True
    )
    verification_status : Mapped[str] = mapped_column(
        String(30),
        default="UNKNOW",
        nullable=False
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