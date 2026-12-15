from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta
from typing import Annotated

from sqlalchemy import and_, select

from litestar import Controller, get
from litestar.di import NamedDependency
from litestar.exceptions import HTTPException, ValidationException
from litestar.params import FromPath, FromQuery, QueryParameter
from app import AsyncSession

from shared.models import AnalyticsEvent


class BiquoteController(Controller):
    path = "/stocks"

    @get("/{id:str}/history")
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
        
        query = select(AnalyticsEvent).where(
            AnalyticsEvent.id == id
        )
        if (source is not None):
            query = query.where(AnalyticsEvent.source == source)

        query = query.filter(and_(AnalyticsEvent.timestamp >= from_, AnalyticsEvent.timestamp <= to))
        
        result = await transaction.scalars(query)
        return []
                  

    # get NVDA -> return list of AnalyticsEvent for NVDA
