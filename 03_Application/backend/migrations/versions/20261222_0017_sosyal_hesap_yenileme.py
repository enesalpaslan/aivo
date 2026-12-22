"""Sosyal hesaba yenileme belirteci, kapsam, görünürlük kısıtı ve yenileme deneme zamanı (FR-22, BR-23, T23.2).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-22 00:06:41.623448+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.db

revision: str = '0017'
down_revision: str | None = '0016'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:

    with op.batch_alter_table('social_accounts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('refresh_token_encrypted', sa.String(length=2000), nullable=True))
        batch_op.add_column(sa.Column('scopes', sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column('visibility_limit', sa.String(length=24), nullable=True))
        batch_op.add_column(sa.Column('refresh_retry_at', app.db.UtcDateTime(timezone=True), nullable=True))




def downgrade() -> None:

    with op.batch_alter_table('social_accounts', schema=None) as batch_op:
        batch_op.drop_column('refresh_retry_at')
        batch_op.drop_column('visibility_limit')
        batch_op.drop_column('scopes')
        batch_op.drop_column('refresh_token_encrypted')


