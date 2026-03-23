from __future__ import annotations

from abc import ABC, abstractmethod

from app.types import MotionCommand, PumpCommand, SensorSnapshot


class SensorSystem(ABC):
    @abstractmethod
    def read(self) -> SensorSnapshot:
        """Return the latest aggregated sensor snapshot."""


class MotorController(ABC):
    @abstractmethod
    def execute(self, command: MotionCommand) -> None:
        """Execute a motion command."""


class PumpController(ABC):
    @abstractmethod
    def execute(self, command: PumpCommand) -> None:
        """Execute a pump command."""
