from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


class EventLogger:
    def info(self, message: str) -> None:
        print(f"[{self._timestamp()}] INFO: {message}")

    def debug(self, message: str) -> None:
        print(f"[{self._timestamp()}] DEBUG: {message}")

    @staticmethod
    def _timestamp() -> str:
        return datetime.now().strftime("%H:%M:%S")


@dataclass
class NullLogger(EventLogger):
    def info(self, message: str) -> None:
        return None

    def debug(self, message: str) -> None:
        return None
