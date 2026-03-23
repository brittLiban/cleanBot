from __future__ import annotations

from app.types import RawSensorFrame
from hardware.interfaces import SensorSystem
from sim.world import SimWorld


class MockSensorSystem(SensorSystem):
    def __init__(self, world: SimWorld) -> None:
        self._world = world

    def read_raw(self) -> RawSensorFrame:
        self._world.advance_tick()
        return self._world.build_raw_sensor_frame()
