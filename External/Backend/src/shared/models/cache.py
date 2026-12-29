from datetime import date, datetime

from sqlalchemy import Date, Float, ForeignKey, String, DateTime, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped, relationship


class Base(DeclarativeBase):
    pass


class Identifier(Base):
    __tablename__ = "identifiers"

    """docstring for Identifier."""

    def __init__(self, identifier: str, topic: str):
        super(Identifier, self).__init__()
        self.identifier = identifier
        self.topic = topic

    # Auto increment key for the id
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    """The unique identifier for the identifier. (lol)"""

    identifier: Mapped[str] = mapped_column(
        String(255), unique=True
    )  # 32 var for lille til cs
    """The event id. This is the common mapped id for events across different sources."""

    topic: Mapped[str] = mapped_column(String(32))

    events: Mapped[list["AnalyticsEvent"]] = relationship(
        back_populates="identifier", cascade="all, delete-orphan"
    )


class AnalyticsEvent(Base):
    __tablename__ = "events"

    """docstring for AnalyticsEvent."""

    def __init__(
        self,
        identifier_id: int,
        timestamp: datetime,
        bid: float,
        high: float | None,
        low: float | None,
        topic: str,
        source: str,
        dt: date,
        id: int | None = None,
    ):
        super(AnalyticsEvent, self).__init__()
        self.identifier_id = identifier_id
        self.timestamp = timestamp
        self.bid = bid
        self.high = high
        self.low = low
        self.topic = topic
        self.source = source
        self.dt = dt

        if id is not None:
            self.id = id

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    identifier_id: Mapped[int] = mapped_column(
        ForeignKey("identifiers.id"), nullable=False
    )
    identifier: Mapped["Identifier"] = relationship(back_populates="events")

    timestamp: Mapped[datetime] = mapped_column(DateTime(False), nullable=False)
    bid: Mapped[float] = mapped_column(Float())
    high: Mapped[float | None] = mapped_column(Float(), nullable=True)
    low: Mapped[float | None] = mapped_column(Float(), nullable=True)
    topic: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32))
    dt: Mapped[date] = mapped_column(Date(), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "identifier_id",
            "timestamp",
            "bid",
            "high",
            "low",
            "topic",
            "source",
            "dt",
            name="uq_all_analytics_event",
        ),
    )

