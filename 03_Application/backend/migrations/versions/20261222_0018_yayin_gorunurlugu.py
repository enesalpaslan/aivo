"""Yayına platformun bildirdiği görünürlük (K-106, FR-22e, T23.3).

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-22 00:25:27.563628+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.db

revision: str = '0018'
down_revision: str | None = '0017'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:

    with op.batch_alter_table('scheduled_posts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('platform_visibility', sa.String(length=24), nullable=True))




def downgrade() -> None:

    with op.batch_alter_table('scheduled_posts', schema=None) as batch_op:
        batch_op.drop_column('platform_visibility')


