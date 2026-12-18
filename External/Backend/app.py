from argparse import ArgumentParser
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
import os
from threading import Thread

import anyio
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from litestar import Litestar, get
from litestar.datastructures import State
from litestar.exceptions import ClientException
from litestar.status_codes import HTTP_409_CONFLICT
from litestar.plugins.sqlalchemy import SQLAlchemySerializationPlugin

from kafka import KafkaProducer

from src.envdefault import EnvDefault
from src.hub import Hub
from src.controllers.live_controller import LiveController
from src.controllers.biquote_controller import BiquoteController
from src.controllers.openskin_controller import OpenskinController
from src.controllers.tcgdex_controller import TCGDexController

class Base(DeclarativeBase): ...

@get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello, World!"}

cache_connection_string = os.environ.get("CACHE_CONNECTION_STRING") or "postgresql+asyncpg://postgres:postgres@localhost:5432/analytics"
bootstrap_servers = os.environ.get("BOOTSTRAP_SERVERS") or "localhost:9092"

@asynccontextmanager
async def db_connection(app: Litestar) -> AsyncGenerator[None, None]:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        cache_string = cache_connection_string
        engine = create_async_engine(cache_string, echo=True)
        app.state.engine = engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        yield
    finally:
        await engine.dispose()


@asynccontextmanager
async def kafka_producer_connection(app: Litestar) -> AsyncGenerator[None, None]:
    producer = getattr(app.state, "producer", None)
    if producer is None:
        producer = KafkaProducer(bootstrap_servers=bootstrap_servers)
        app.state.producer = producer
    try:
        yield
    finally:
        producer.close()

@asynccontextmanager
async def hub_connection(app: Litestar) -> AsyncGenerator[None, None]:
    hub = getattr(app.state, "hub", None)
    if hub is None:
        hub = Hub(bootstrap_servers)
        app.state.hub = hub
    try:
        Thread(target=lambda: anyio.run(hub.run)).start()
        yield
    finally:
        pass

sessionmaker = async_sessionmaker(expire_on_commit=False)
async def provide_transaction(state: State) -> AsyncGenerator[AsyncSession, None]:
    async with sessionmaker(bind=state.engine) as session:
        try:
            async with session.begin():
                yield session
        except IntegrityError as exc:
            raise ClientException(
                status_code=HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

async def provide_kafka_producer(state: State) -> AsyncGenerator[KafkaProducer, None]:
    yield state.producer

async def provide_hub(state: State) -> AsyncGenerator[Hub, None]:
    yield state.hub

app = Litestar(
    route_handlers=[root, BiquoteController, OpenskinController, TCGDexController, LiveController],
    dependencies={"transaction": provide_transaction, "kafka_producer": provide_kafka_producer, "hub": provide_hub},
    lifespan=[db_connection, kafka_producer_connection, hub_connection],
    plugins=[SQLAlchemySerializationPlugin()]
)
