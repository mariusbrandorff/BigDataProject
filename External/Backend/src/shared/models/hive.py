from datetime import datetime

from sqlalchemy import Float, String, DateTime
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped


class Base(DeclarativeBase):
    pass

class AnalyticsEvent(Base):
    __tablename__ = "events"

    """docstring for AnalyticsEvent."""
    def __init__(self, arg):
        super(AnalyticsEvent, self).__init__()

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(False))
    bid: Mapped[float] = mapped_column(Float())
    high: Mapped[float] = mapped_column(Float(), nullable=True)
    low: Mapped[float] = mapped_column(Float(), nullable=True)
    topic: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32))
    dt: Mapped[str] = mapped_column(String(10))
