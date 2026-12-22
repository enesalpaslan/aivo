"""Projeye ve seri konusuna trend fikri bağlantısı (FR-24, T24.5, K-117).

Revision ID: 0020
Revises: 0019
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table, name in (
        ("video_projects", "fk_projects_trend_idea"),
        ("series_topics", "fk_topics_trend_idea"),
    ):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.add_column(sa.Column("trend_idea_id", sa.Integer(), nullable=True))
            batch_op.create_index(f"ix_{table}_trend_idea_id", ["trend_idea_id"])
            batch_op.create_foreign_key(
                name, "trend_ideas", ["trend_idea_id"], ["id"], ondelete="SET NULL"
            )


def downgrade() -> None:
    for table, name in (
        ("series_topics", "fk_topics_trend_idea"),
        ("video_projects", "fk_projects_trend_idea"),
    ):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.drop_constraint(name, type_="foreignkey")
            batch_op.drop_index(f"ix_{table}_trend_idea_id")
            batch_op.drop_column("trend_idea_id")
