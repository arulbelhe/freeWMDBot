from datetime import datetime
from typing import Callable


class AppLogger:
    def __init__(self, sink: Callable[[str], None]) -> None:
        self._sink = sink

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._sink(f"[{timestamp}] {message}")
