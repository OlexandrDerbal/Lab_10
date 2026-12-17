"""Опис товару."""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade() -> None:
    op.add_column("products", sa.Column("description", sa.Text, nullable=True))


def downgrade() -> None:
    op.drop_column("products", "description")
