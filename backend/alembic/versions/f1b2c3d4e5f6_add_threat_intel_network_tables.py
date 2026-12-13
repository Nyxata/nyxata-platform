"""add threat intel network tables and org opt-in settings

Revision ID: f1b2c3d4e5f6
Revises: e7c2a1b9f834
Create Date: 2026-10-19 02:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f1b2c3d4e5f6'
down_revision: str | None = 'e7c2a1b9f834'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = inspector.get_table_names()

    # 1. Add opt-in columns to organizations
    if 'organizations' in tables:
        org_columns = [c['name'] for c in inspector.get_columns('organizations')]
        if 'opt_in_share_threat_intel' not in org_columns:
            op.add_column(
                'organizations',
                sa.Column('opt_in_share_threat_intel', sa.Boolean(), server_default='false', nullable=False)
            )
        if 'opt_in_consume_threat_intel' not in org_columns:
            op.add_column(
                'organizations',
                sa.Column('opt_in_consume_threat_intel', sa.Boolean(), server_default='true', nullable=False)
            )

    # 2. Create shared_threat_indicators table
    if 'shared_threat_indicators' not in tables:
        op.create_table(
            'shared_threat_indicators',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('indicator_type', sa.String(length=50), nullable=False),
            sa.Column('pattern_signature', sa.Text(), nullable=False),
            sa.Column('indicator_hash', sa.String(length=64), nullable=False),
            sa.Column('category', sa.String(length=50), nullable=False),
            sa.Column('severity', sa.String(length=20), server_default='HIGH', nullable=False),
            sa.Column('confidence_score', sa.Float(), server_default='0.5', nullable=False),
            sa.Column('corroboration_count', sa.Integer(), server_default='1', nullable=False),
            sa.Column('status', sa.String(length=30), server_default='PENDING_VALIDATION', nullable=False),
            sa.Column('metadata_info', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('indicator_hash')
        )
        op.create_index(op.f('ix_shared_threat_indicators_id'), 'shared_threat_indicators', ['id'], unique=False)
        op.create_index(op.f('ix_shared_threat_indicators_indicator_type'), 'shared_threat_indicators', ['indicator_type'], unique=False)
        op.create_index(op.f('ix_shared_threat_indicators_indicator_hash'), 'shared_threat_indicators', ['indicator_hash'], unique=True)
        op.create_index(op.f('ix_shared_threat_indicators_category'), 'shared_threat_indicators', ['category'], unique=False)
        op.create_index(op.f('ix_shared_threat_indicators_status'), 'shared_threat_indicators', ['status'], unique=False)

    # 3. Create threat_indicator_submissions table
    if 'threat_indicator_submissions' not in tables:
        op.create_table(
            'threat_indicator_submissions',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('indicator_id', sa.UUID(), nullable=False),
            sa.Column('pseudonym_org_hash', sa.String(length=64), nullable=False),
            sa.Column('observed_severity', sa.String(length=20), server_default='HIGH', nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(['indicator_id'], ['shared_threat_indicators.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_threat_indicator_submissions_id'), 'threat_indicator_submissions', ['id'], unique=False)
        op.create_index(op.f('ix_threat_indicator_submissions_indicator_id'), 'threat_indicator_submissions', ['indicator_id'], unique=False)
        op.create_index(op.f('ix_threat_indicator_submissions_pseudonym_org_hash'), 'threat_indicator_submissions', ['pseudonym_org_hash'], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = inspector.get_table_names()

    if 'threat_indicator_submissions' in tables:
        op.drop_table('threat_indicator_submissions')
    if 'shared_threat_indicators' in tables:
        op.drop_table('shared_threat_indicators')
    if 'organizations' in tables:
        org_columns = [c['name'] for c in inspector.get_columns('organizations')]
        if 'opt_in_consume_threat_intel' in org_columns:
            op.drop_column('organizations', 'opt_in_consume_threat_intel')
        if 'opt_in_share_threat_intel' in org_columns:
            op.drop_column('organizations', 'opt_in_share_threat_intel')
