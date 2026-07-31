"""add pdf extraction fields to documents

Revision ID: 6f7e8d9c0a1b
Revises: 45a40b4e93aa
Create Date: 2026-07-31 22:48:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6f7e8d9c0a1b'
down_revision: Union[str, Sequence[str], None] = '45a40b4e93aa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('documents', sa.Column('text_file_path', sa.String(), nullable=True))
    op.add_column('documents', sa.Column('page_count', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('extraction_status', sa.String(), server_default='PENDING', nullable=False))


def downgrade() -> None:
    op.drop_column('documents', 'extraction_status')
    op.drop_column('documents', 'page_count')
    op.drop_column('documents', 'text_file_path')
