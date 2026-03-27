"""task_queue_runtime

Revision ID: 20260323_0002
Revises: 20260323_0001
Create Date: 2026-03-23 13:08:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260323_0002'
down_revision: Union[str, Sequence[str], None] = '20260323_0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('generation_tasks', schema=None) as batch_op:
        batch_op.alter_column('campaign_id', existing_type=sa.String(length=36), nullable=True)
        batch_op.add_column(sa.Column('task_type', sa.String(length=32), nullable=False, server_default='generate_report'))
        batch_op.add_column(sa.Column('target_type', sa.String(length=32), nullable=False, server_default='campaign'))
        batch_op.add_column(sa.Column('target_id', sa.String(length=36), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('payload', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('result_payload', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('attempt_count', sa.Integer(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('max_attempts', sa.Integer(), nullable=False, server_default='3'))
        batch_op.add_column(sa.Column('timeout_seconds', sa.Integer(), nullable=False, server_default='900'))
        batch_op.add_column(sa.Column('available_at', sa.DateTime(timezone=True), nullable=False, server_default='1970-01-01 00:00:00+00:00'))
        batch_op.add_column(sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('lease_expires_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index('ix_generation_tasks_task_type', ['task_type'], unique=False)
        batch_op.create_index('ix_generation_tasks_target_id', ['target_id'], unique=False)

    op.execute(sa.text("UPDATE generation_tasks SET task_type = 'generate_report' WHERE task_type = '' OR task_type IS NULL"))
    op.execute(sa.text("UPDATE generation_tasks SET target_type = 'campaign' WHERE target_type = '' OR target_type IS NULL"))
    op.execute(sa.text("UPDATE generation_tasks SET target_id = campaign_id WHERE (target_id = '' OR target_id IS NULL) AND campaign_id IS NOT NULL"))
    op.execute(sa.text("UPDATE generation_tasks SET available_at = created_at WHERE available_at = '1970-01-01 00:00:00+00:00' OR available_at IS NULL"))


def downgrade() -> None:
    with op.batch_alter_table('generation_tasks', schema=None) as batch_op:
        batch_op.drop_index('ix_generation_tasks_target_id')
        batch_op.drop_index('ix_generation_tasks_task_type')
        batch_op.drop_column('lease_expires_at')
        batch_op.drop_column('heartbeat_at')
        batch_op.drop_column('available_at')
        batch_op.drop_column('timeout_seconds')
        batch_op.drop_column('max_attempts')
        batch_op.drop_column('attempt_count')
        batch_op.drop_column('result_payload')
        batch_op.drop_column('payload')
        batch_op.drop_column('target_id')
        batch_op.drop_column('target_type')
        batch_op.drop_column('task_type')
        batch_op.alter_column('campaign_id', existing_type=sa.String(length=36), nullable=False)
