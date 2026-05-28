from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("slug", sa.String(96), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("summary", sa.String(320), nullable=False),
        sa.Column("ai_summary", sa.String(320), nullable=True),
        sa.Column("description_markdown", sa.Text(), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("author_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("version", sa.String(32), nullable=False, server_default="0.0.1"),
        sa.Column("license", sa.String(64), nullable=False, server_default="MIT"),
        sa.Column("language", sa.JSON(), nullable=False),
        sa.Column("github", sa.String(128), nullable=True),
        sa.Column("source", sa.String(16), nullable=False, server_default="manual"),
        sa.Column("size", sa.String(64), nullable=False, server_default=""),
        sa.Column("install", sa.JSON(), nullable=False),
        sa.Column("sparkline", sa.JSON(), nullable=False),
        sa.Column("featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_assets_slug", "assets", ["slug"], unique=True)
    op.create_index("ix_assets_category", "assets", ["category"])
    op.create_index("ix_assets_type", "assets", ["type"])
    op.create_index("ix_assets_author_id", "assets", ["author_id"])

    op.create_table(
        "install_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("asset_id", sa.Uuid(), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column(
            "occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("anon_token", sa.String(64), nullable=False),
    )
    op.create_index("ix_install_events_asset_id", "install_events", ["asset_id"])
    op.create_index("ix_install_events_anon_token", "install_events", ["anon_token"])


def downgrade() -> None:
    op.drop_index("ix_install_events_anon_token", table_name="install_events")
    op.drop_index("ix_install_events_asset_id", table_name="install_events")
    op.drop_table("install_events")
    op.drop_index("ix_assets_author_id", table_name="assets")
    op.drop_index("ix_assets_type", table_name="assets")
    op.drop_index("ix_assets_category", table_name="assets")
    op.drop_index("ix_assets_slug", table_name="assets")
    op.drop_table("assets")
