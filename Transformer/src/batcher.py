from threading import Thread
from time import sleep, time
from typing import Any, Callable


class Batcher(object):
    """docstring for Batcher."""

    size: int
    on_batch: Callable[..., object]
    timeout: int

    last_batch_add: int
    batch: list[Any]

    timeout_thread: Thread

    def __init__(self, size, on_batch: Callable[[list], object], timeout: int = 500):
        self.size = size
        self.on_batch = on_batch
        self.timeout = timeout

        self.last_batch_add = int(time() * 1000)
        self.batch = []

        self.timeout_thread = Thread(None, target=self.timeout_check)
        self.timeout_thread.start()


    def timeout_check(self):
        while True:
            if len(self.batch) > 0:
                now = int(time() * 1000)
                if now - self.last_batch_add > self.timeout:
                    print("Timeout batching")
                    self.run()
                    self.last_batch_add = now
            sleep(25/1000)
    
    def run(self) -> None:
        if (len(self.batch) == 0): return
        Thread(None, target=self.on_batch, daemon=True, args=[self.batch.copy()]).start()
        self.batch.clear()

    def add(self, element: Any) -> None:
        self.batch.append(element)
        self.last_batch_add = int(time() * 1000)
        if (len(self.batch) >= self.size):
            self.run()
