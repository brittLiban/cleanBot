from __future__ import annotations

from app.types import PumpCommand
from hardware.interfaces import PumpController
from sim.world import SimWorld


class MockPumpController(PumpController):
    def __init__(self, world: SimWorld) -> None:
        self._world = world

    def execute(self, command: PumpCommand) -> None:
        self._world.set_pump(command.enabled)
        self._world.mark_current_cell_if_cleaning()
