"""Baseline schema for existing and new IPO Tracker databases.

For databases created by the earlier application startup create_all(), this
revision safely creates only missing tables. It deliberately does not drop
application data on downgrade; future schema changes should use explicit,
reviewed Alembic operations.
"""
from alembic import op

from app.database import Base
import app.models  # noqa: F401 - register mapped tables

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    # Baseline downgrade is intentionally non-destructive.
    pass
