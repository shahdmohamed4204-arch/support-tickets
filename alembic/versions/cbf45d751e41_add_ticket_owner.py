"""add ticket owner

Revision ID: cbf45d751e41
Revises: 58cd488a074b
Create Date: 2026-12-30 02:05:52.963986

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cbf45d751e41'
down_revision: Union[str, Sequence[str], None] = '58cd488a074b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    with op.batch_alter_table("tickets") as batch_op:
        batch_op.add_column(
            sa.Column("owner_id", sa.Integer(), nullable=True)
        )
        batch_op.create_index(
            "ix_tickets_owner_id",
            ["owner_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_tickets_owner_id_users",
            "users",
            ["owner_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("tickets") as batch_op:
        batch_op.drop_constraint(
            "fk_tickets_owner_id_users",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_tickets_owner_id")
        batch_op.drop_column("owner_id")
