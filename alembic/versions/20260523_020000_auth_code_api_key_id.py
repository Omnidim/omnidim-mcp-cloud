from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_auth_code_api_key_id"
down_revision: str | Sequence[str] | None = "0002_authorization_request"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "oauth_authorization_code",
        sa.Column("odoo_api_key_id", sa.Integer(), nullable=True),
    )
    op.execute("UPDATE oauth_authorization_code SET odoo_api_key_id = 0 WHERE odoo_api_key_id IS NULL")
    op.alter_column("oauth_authorization_code", "odoo_api_key_id", nullable=False)


def downgrade() -> None:
    op.drop_column("oauth_authorization_code", "odoo_api_key_id")
