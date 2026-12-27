from dataclasses import dataclass
from datetime import datetime
import io
import json
from typing import Any

import anyio
from litestar import Controller, WebSocket, websocket
from litestar.di import NamedDependency
from litestar.exceptions import WebSocketDisconnect
import msgspec
import pandas as pd

from src.hub import Hub

class VolatilityTick(msgspec.Struct):
    id: str
    topic: str
    observed_variance: float
    predicted_variance: float
    predicted_volatility: float
    timestamp: datetime
{
	"id": "XAUUSD",
	"topic": "biquote",
	"observed_variance": 0.00010002910687471863,
	"predicted_variance": 9.981176327073161e-05,
	"predicted_volatility": 0.009990583730229761,
	"timestamp": "2026-12-22T23:47:45"
}

class LiveController(Controller):
    """docstring for LiveController."""

    path = "/live"

    @websocket("/")
    async def handler(self, hub: NamedDependency[Hub], socket: WebSocket) -> None:
        await socket.accept()
        should_stop = anyio.Event()
        queue = hub.subscribe()

        topic_translation = {
            "stocks": ["biquote_out_parquet", "biquote_out_volatility"],
            "cs": ["openskin_out_parquet", "openskin_out_volatility"],
            "pokemon": ["tcgdex_out_parquet", "tcgdex_out_volatility"],
        }
        filtered: list[
            tuple[str, str]
        ] = []  # List of (topic, id) tuples to filter messages by

        async def handle_stream() -> None:
            while not should_stop.is_set():
                try:
                    event = await queue.get()

                    if not filtered: # Not requesting anything just keep waiting
                        continue

                    if event.topic.endswith("out_volatility"):
                        # Volatility
                        tick = msgspec.json.decode(event.value, type=VolatilityTick)
                        
                        if filtered and (event.topic, tick.id) in filtered:
                            await socket.send_text(
                                msgspec.json.encode({
                                    "type": "volatility", 
                                    "value": tick})
                                .decode()
                            )
                        continue

                    buffer = io.BytesIO(event.value)
                    df = pd.read_parquet(buffer).astype(
                        {
                            "id": "string[pyarrow]",
                            "bid": "double[pyarrow]",
                            "high": "double[pyarrow]",
                            "low": "double[pyarrow]",
                            "timestamp": "timestamp[us][pyarrow]",
                        }
                    )

                    # Get id from dataframe
                    filtered_events = []
                    for f in df.itertuples():
                        if filtered and (event.topic, f.id) not in filtered:
                            continue

                        # Serialize it and send it over websocket.
                        serialized_event = {
                            "topic": event.topic,
                            "id": f.id,
                            "bid": f.bid,
                            "high": f.high,
                            "low": f.low,
                            "timestamp": f.timestamp.isoformat(),  # type: ignore
                        }
                        filtered_events.append(serialized_event)

                    if filtered_events:
                        await socket.send_text(
                            json.dumps({"type": "events", "value": filtered_events})
                        )

                except WebSocketDisconnect:
                    should_stop.set()
                    break

                except Exception as e:
                    await socket.send_json({"error": str(e)})
                    should_stop.set()

        async def handle_receive() -> Any:
            nonlocal filtered
            await socket.send_json({"handle_receive": "start"})
            while not should_stop.is_set():
                raw_event = await socket.receive()
                if raw_event["type"] == "websocket.disconnect":
                    should_stop.set()
                    break

                payload = raw_event.get("text")
                if payload is None:
                    payload = raw_event.get("bytes")
                if payload is None:
                    continue

                try:
                    event = msgspec.json.decode(payload)
                except (msgspec.DecodeError, TypeError):
                    await socket.send_json({"error": "Invalid JSON WebSocket message"})
                    continue

                if event.get("type") == "filter":
                    _filter: list[tuple[str, str]] = event.get("filter")
                    filtered = [
                        (topic, x[1]) for x in _filter for topic in topic_translation[x[0]]
                    ]

                    volatility_topics = [
                        topic
                        for topic, _ in filtered
                        if topic.endswith("_out_volatility")
                    ]

                    asset_ids = list({asset_id for _, asset_id in filtered})

                    cached_predictions = hub.get_latest_volatility(
                        volatility_topics,
                        asset_ids,
                    )

                    for prediction in cached_predictions:
                        await socket.send_text(
                            msgspec.json.encode({
                                "type": "volatility",
                                "value": msgspec.json.decode(
                                    prediction,
                                    type=VolatilityTick,
                                ),
                            }).decode()
                        )
                    await socket.send_json(
                        {"handle_receive": "filter_updated", "filter": filtered}
                    )
                else:
                    await socket.send_json(
                        {"handle_receive": "unknown_event", "event": event}
                    )

        try:
            async with anyio.create_task_group() as tg:
                tg.start_soon(handle_stream)
                tg.start_soon(handle_receive)
        except WebSocketDisconnect:
            should_stop.set()

