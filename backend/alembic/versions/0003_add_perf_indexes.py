from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # Composite index on install_events (asset_id, occurred_at) — converts date-filtered
    # count queries from full-scan to range-scan on the compound key.
    op.create_index(
        "ix_install_events_asset_id_occurred_at",
        "install_events",
        ["asset_id", "occurred_at"],
    )

    # Index on assets (updated_at DESC) — used by recent_assets, _activity_feed,
    # _velocity_buckets, and sort=updated queries.
    op.create_index(
        "ix_assets_updated_at",
        "assets",
        [sa.text("updated_at DESC")],
    )

    # Partial index on assets (featured) WHERE featured = TRUE — small filtered index
    # that keeps featured_assets queries off the full table scan.
    op.create_index(
        "ix_assets_featured_true",
        "assets",
        ["featured"],
        postgresql_where=sa.text("featured = TRUE"),
    )


def downgrade() -> None:
    op.drop_index("ix_assets_featured_true", table_name="assets")
    op.drop_index("ix_assets_updated_at", table_name="assets")
    op.drop_index("ix_install_events_asset_id_occurred_at", table_name="install_events")
