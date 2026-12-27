"""add idempotency fields to ingestion jobs

Revision ID: 4b0dc9369e4e
Revises: b6eb302cc111
Create Date: 2026-12-27 13:05:39.016312

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4b0dc9369e4e'
down_revision: Union[str, Sequence[str], None] = 'b6eb302cc111'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.add_column(
        'ingestion_jobs',
        sa.Column('idempotency_key', sa.String(length=255), nullable=True)
    )

    op.add_column(
        'ingestion_jobs',
        sa.Column('request_hash', sa.String(length=64), nullable=True)
    )

    op.create_unique_constraint(
        'uq_ingestion_jobs_idempotency_key',
        'ingestion_jobs',
        ['idempotency_key']
    )


def downgrade() -> None:
    op.drop_constraint(
        'uq_ingestion_jobs_idempotency_key',
        'ingestion_jobs',
        type_='unique'
    )

    op.drop_column('ingestion_jobs', 'request_hash')
    op.drop_column('ingestion_jobs', 'idempotency_key')
