"""Expand identifier length for asset names.

Revision ID: c51f84c877a2
Revises: ba20f208d868
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c51f84c877a2"
down_revision: Union[str, Sequence[str], None] = "ba20f208d868"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "identifiers",
        "identifier",
        existing_type=sa.String(length=32),
        type_=sa.String(length=255),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "identifiers",
        "identifier",
        existing_type=sa.String(length=256),
        type_=sa.String(length=32),
        existing_nullable=False,
    )
