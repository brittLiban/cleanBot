from __future__ import annotations

from abc import ABC, abstractmethod

from app.types import MotionProgress, MotionRequest, PumpCommand, RawSensorFrame


class SensorSystem(ABC):
    @abstractmethod
    def read_raw(self) -> RawSensorFrame:
        """Return the latest raw hardware sensor frame."""


class DriveBase(ABC):
    @abstractmethod
    def submit(self, request: MotionRequest) -> None:
        """Submit a motion request to the drive base."""

    @abstractmethod
    def stop(self) -> None:
        """Stop any active drive motion immediately."""

    @abstractmethod
    def status(self) -> MotionProgress:
        """Return current drive progress."""


class PumpController(ABC):
    @abstractmethod
    def execute(self, command: PumpCommand) -> None:
        """Execute a pump command."""
