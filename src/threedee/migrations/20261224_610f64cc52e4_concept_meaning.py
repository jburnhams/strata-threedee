"""concept meaning

Revision ID: 610f64cc52e4
Revises: 0865b4423309
Create Date: 2026-12-24 18:54:17.844660

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "610f64cc52e4"
down_revision: str | Sequence[str] | None = "0865b4423309"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("concepts", schema=None) as batch_op:
        batch_op.add_column(sa.Column("meaning", sa.String(length=40), server_default="", nullable=False))
        batch_op.create_index(batch_op.f("ix_concepts_meaning"), ["meaning"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("concepts", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_concepts_meaning"))
        batch_op.drop_column("meaning")
