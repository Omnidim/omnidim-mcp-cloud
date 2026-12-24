from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008_authorize_attempts"
down_revision: str | Sequence[str] | None = "0007_client_id_url_length"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "oauth_authorize_attempts",
        sa.Column("address_hash", sa.Text(), primary_key=True),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("oauth_authorize_attempts")
