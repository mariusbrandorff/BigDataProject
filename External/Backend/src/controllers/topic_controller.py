from abc import abstractmethod
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta
from typing import Annotated, Sequence

import anyio

from sqlalchemy import and_, select

from litestar import Controller, get, post
from litestar.di import NamedDependency
from litestar.exceptions import HTTPException, ValidationException
from litestar.params import FromPath, FromQuery, QueryParameter
from kafka import KafkaProducer
from sqlalchemy.engine.row import Row
from src.controllers.dto import AnalyticsEventDTO, IdentifierDTO
from app import AsyncSession

from src.shared.models.cache import AnalyticsEvent, Identifier


class TopicController(Controller):
    topic: str | None = None


    @get("/", return_dto=IdentifierDTO)
    async def all_ids(self, transaction: NamedDependency[AsyncSession]) -> list[Identifier]:
        query = select(Identifier).where(Identifier.topic == self.topic)
        return list((await transaction.execute(query)).scalars().all())

    
    @get("/{id:str}/history", return_dto=AnalyticsEventDTO)
    async def history(
        self,
        transaction: NamedDependency[AsyncSession],
        id: FromPath[str],
        source: FromQuery[str | None] = None,
        from_: Annotated[date | None, QueryParameter(query="from")] = None,
        to: FromQuery[date | None] = None,
    ) -> list[AnalyticsEvent]:
        
        if (from_ is None and to is not None):
            raise ValidationException("To cannot be set without from")
        
        if (from_ is not None and to is not None and from_ > to):
            raise ValidationException("From cannot be greater than to")
        
        if from_ is None: from_ = date.today() - relativedelta(months=1) # Default to 31 days ago
        if to is None: to = date.today()
        
        query = select(AnalyticsEvent).join(Identifier).where(
            Identifier.identifier == id,
            AnalyticsEvent.topic == self.topic
        )
        
        if (source is not None):
            query = query.where(AnalyticsEvent.source == source)

        query = query.filter(and_(AnalyticsEvent.dt >= from_, AnalyticsEvent.dt <= to))
        
        result = (await transaction.execute(query)).scalars().all()
        
        result = [
            AnalyticsEvent(
                id=event.id,
                identifier_id=event.identifier_id,
                timestamp=event.timestamp,
                bid=event.bid,
                high=event.high,
                low=event.low,
                topic=event.topic,
                source=event.source,
                dt=event.dt
            ) for event in result
        ]

        return result

    
    @abstractmethod
    def subscribe_valid(self, id: str) -> bool:
        return True
    
    @post("/{id:str}", status_code=200)
    async def subscribe(self, kafka_producer: NamedDependency[KafkaProducer], id: str) -> None:
        if not self.subscribe_valid(id):
            raise HTTPException(status_code=400, detail=f"Invalid id: {id}")
        future = kafka_producer.send(f"{self.topic}_in", id.encode("utf-8"))
        await anyio.to_thread.run_sync(lambda: future.get(timeout=10))
