"""report_feedback_signals

Revision ID: 20260323_0003
Revises: 20260323_0002
Create Date: 2026-03-23 18:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260323_0003'
down_revision: Union[str, Sequence[str], None] = '20260323_0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('report_feedback', schema=None) as batch_op:
        batch_op.add_column(sa.Column('adopted', sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column('title_usable', sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column('selected_note_card_key', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('needs_rewrite', sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('report_feedback', schema=None) as batch_op:
        batch_op.drop_column('needs_rewrite')
        batch_op.drop_column('selected_note_card_key')
        batch_op.drop_column('title_usable')
        batch_op.drop_column('adopted')
