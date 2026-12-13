"""add policy_versions table

Revision ID: e7c2a1b9f834
Revises: d8b5c1a7e234
Create Date: 2026-10-19 00:15:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e7c2a1b9f834'
down_revision: str | None = 'd8b5c1a7e234'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = inspector.get_table_names()

    if 'policy_versions' not in tables:
        op.create_table(
            'policy_versions',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('version_number', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('source_filename', sa.String(length=255), nullable=False),
            sa.Column('source_type', sa.String(length=50), nullable=False),
            sa.Column('status', sa.String(length=50), server_default='PENDING_REVIEW', nullable=False),
            sa.Column('proposed_rules', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
            sa.Column('activated_rules_count', sa.Integer(), server_default='0', nullable=False),
            sa.Column('created_by_user_id', sa.UUID(), nullable=True),
            sa.Column('activated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('organization_id', sa.UUID(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_policy_versions_id'), 'policy_versions', ['id'], unique=False)
        op.create_index(op.f('ix_policy_versions_version_number'), 'policy_versions', ['version_number'], unique=False)
        op.create_index(op.f('ix_policy_versions_status'), 'policy_versions', ['status'], unique=False)
        op.create_index(op.f('ix_policy_versions_organization_id'), 'policy_versions', ['organization_id'], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = inspector.get_table_names()

    if 'policy_versions' in tables:
        op.drop_index(op.f('ix_policy_versions_organization_id'), table_name='policy_versions')
        op.drop_index(op.f('ix_policy_versions_status'), table_name='policy_versions')
        op.drop_index(op.f('ix_policy_versions_version_number'), table_name='policy_versions')
        op.drop_index(op.f('ix_policy_versions_id'), table_name='policy_versions')
        op.drop_table('policy_versions')
