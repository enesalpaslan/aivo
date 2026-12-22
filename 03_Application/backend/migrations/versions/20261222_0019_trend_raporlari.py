"""Trend raporu, kaynak videoları ve fikirleri (FR-23, FR-24, T24.1).

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-22 01:32:41.634640+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.db

revision: str = '0019'
down_revision: str | None = '0018'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:

    op.create_table('trend_reports',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', name='trendstatus', native_enum=False, length=16), nullable=False),
    sa.Column('step', sa.Enum('RESEARCH', 'COLLECT', 'ANALYZE', 'ADAPT', name='trendstep', native_enum=False, length=16), nullable=True),
    sa.Column('reason', sa.Enum('NO_SOURCES', 'ANALYSIS_FAILED', 'NO_VALID_IDEAS', 'SOURCE_UNAVAILABLE', 'AI_UNAVAILABLE', name='trendfailreason', native_enum=False, length=24), nullable=True),
    sa.Column('queries', sa.JSON(), nullable=False),
    sa.Column('started_at', app.db.UtcDateTime(timezone=True), nullable=False),
    sa.Column('finished_at', app.db.UtcDateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_trend_reports_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_trend_reports'))
    )
    with op.batch_alter_table('trend_reports', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_trend_reports_started_at'), ['started_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_trend_reports_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_trend_reports_user_id'), ['user_id'], unique=False)

    op.create_table('trend_ideas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('report_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('hook', sa.String(length=200), nullable=False),
    sa.Column('outline', sa.JSON(), nullable=False),
    sa.Column('source_video_ids', sa.JSON(), nullable=False),
    sa.Column('use_count', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['report_id'], ['trend_reports.id'], name=op.f('fk_trend_ideas_report_id_trend_reports'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_trend_ideas'))
    )
    with op.batch_alter_table('trend_ideas', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_trend_ideas_report_id'), ['report_id'], unique=False)

    op.create_table('trend_videos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('report_id', sa.Integer(), nullable=False),
    sa.Column('platform_video_id', sa.String(length=32), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('channel', sa.String(length=200), nullable=False),
    sa.Column('duration', sa.Integer(), nullable=False),
    sa.Column('views', sa.Integer(), nullable=False),
    sa.Column('published_at', app.db.UtcDateTime(timezone=True), nullable=False),
    sa.Column('thumbnail_url', sa.String(length=500), nullable=False),
    sa.Column('url', sa.String(length=500), nullable=False),
    sa.Column('analysis', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['report_id'], ['trend_reports.id'], name=op.f('fk_trend_videos_report_id_trend_reports'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_trend_videos'))
    )
    with op.batch_alter_table('trend_videos', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_trend_videos_report_id'), ['report_id'], unique=False)




def downgrade() -> None:

    with op.batch_alter_table('trend_videos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_trend_videos_report_id'))

    op.drop_table('trend_videos')
    with op.batch_alter_table('trend_ideas', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_trend_ideas_report_id'))

    op.drop_table('trend_ideas')
    with op.batch_alter_table('trend_reports', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_trend_reports_user_id'))
        batch_op.drop_index(batch_op.f('ix_trend_reports_status'))
        batch_op.drop_index(batch_op.f('ix_trend_reports_started_at'))

    op.drop_table('trend_reports')

