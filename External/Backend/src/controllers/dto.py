from litestar.plugins.sqlalchemy import SQLAlchemyDTO, SQLAlchemyDTOConfig

from src.shared.models.cache import AnalyticsEvent

class AnalyticsEventDTO(SQLAlchemyDTO[AnalyticsEvent]):
    config = SQLAlchemyDTOConfig(exclude={"identifier"})