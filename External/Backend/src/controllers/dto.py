from litestar.plugins.sqlalchemy import SQLAlchemyDTO, SQLAlchemyDTOConfig

from src.shared.models.cache import AnalyticsEvent, Identifier

class IdentifierDTO(SQLAlchemyDTO[Identifier]):
    config = SQLAlchemyDTOConfig(exclude={"events"})

class AnalyticsEventDTO(SQLAlchemyDTO[AnalyticsEvent]):
    config = SQLAlchemyDTOConfig(exclude={"identifier"})