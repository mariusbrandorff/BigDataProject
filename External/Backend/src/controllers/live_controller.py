from datetime import datetime
import io
import json
from typing import Any, AsyncGenerator

import anyio
from litestar import Controller, WebSocket, websocket
from litestar.di import NamedDependency
from litestar.exceptions import WebSocketDisconnect
from litestar.handlers import send_websocket_stream
import pandas as pd

from src.hub import Hub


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
        filtered: list[tuple[str, str]] = [] # List of (topic, id) tuples to filter messages by

        async def handle_stream() -> AsyncGenerator[str, None]:
            while not should_stop.is_set():
                try:
                    # TODO: Split the volatility and the not volatility
                    event = await queue.get()

                    buffer = io.BytesIO(event.value)
                    df = pd.read_parquet(buffer).astype({"id": "string[pyarrow]", "bid": "double[pyarrow]", "high": "double[pyarrow]", "low": "double[pyarrow]", "timestamp": "timestamp[us][pyarrow]"})
                    
                    # Get id from dataframe
                    filtered_events = []
                    for f in df.itertuples():
                        if filtered and (event.topic, f.id) not in filtered:
                            print(event.topic, f.id, "Not in filter")
                            continue

                        # Serialize it and send it over websocket.
                        serialized_event = {
                            "topic": event.topic,
                            "id": f.id,
                            "bid": f.bid,
                            "high": f.high,
                            "low": f.low,
                            "timestamp": f.timestamp.isoformat() # type: ignore
                        }
                        filtered_events.append(serialized_event)
                    if len(filtered_events) > 0:
                        yield json.dumps(filtered_events)
                except Exception as e:
                    await socket.send_json({"error": str(e)})
                    should_stop.set()

        async def handle_receive() -> Any:
            await socket.send_json({"handle_receive": "start"})
            async for event in socket.iter_json():
                if event.get("type") == "filter":
                    filtered = [(topic_translation[x[0]], x[1]) for x in event.get("filter", [])]
                    await socket.send_json({"handle_receive": "filter_updated", "filter": filtered})
                else:
                    await socket.send_json({"handle_receive": "unknown_event", "event": event})

        try:
            async with anyio.create_task_group() as tg:
                tg.start_soon(send_websocket_stream, socket, handle_stream())
                tg.start_soon(handle_receive)
        except WebSocketDisconnect:
            should_stop.set()

    