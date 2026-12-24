from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_client_id_url_length"
down_revision: str | Sequence[str] | None = "0006_grant_browser_id_index"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = (
    "oauth_client",
    "oauth_authorization_code",
    "oauth_authorization_request",
    "oauth_access_token",
    "oauth_refresh_token",
)


def _resize(length: int) -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    for table in TABLES:
        op.alter_column(table, "client_id", type_=sa.String(length), existing_nullable=False)


def upgrade() -> None:
    _resize(512)


def downgrade() -> None:
    _resize(64)
