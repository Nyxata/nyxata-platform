"""add master_api_key and ai_provider to organizations

Revision ID: d8b5c1a7e234
Revises: 64e0691d3eea
Create Date: 2026-10-18 23:25:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd8b5c1a7e234'
down_revision: str | None = '64e0691d3eea'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_columns = [col['name'] for col in inspector.get_columns('organizations')]

    if 'master_api_key' not in existing_columns:
        op.add_column('organizations', sa.Column('master_api_key', sa.String(length=512), nullable=True))
    if 'ai_provider' not in existing_columns:
        op.add_column('organizations', sa.Column('ai_provider', sa.String(length=50), server_default='openai', nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_columns = [col['name'] for col in inspector.get_columns('organizations')]

    if 'ai_provider' in existing_columns:
        op.drop_column('organizations', 'ai_provider')
    if 'master_api_key' in existing_columns:
        op.drop_column('organizations', 'master_api_key')
