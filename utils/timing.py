"""High-resolution execution timer for AI productivity tracking (FR-092)."""

from __future__ import annotations

import time
from types import TracebackType
from typing import Optional, Type


class Timer:
    """Context manager measuring elapsed wall-clock seconds."""

    def __init__(self) -> None:
        self._start: float = 0.0
        self.elapsed_seconds: float = 0.0

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        self.elapsed_seconds = round(time.perf_counter() - self._start, 2)
