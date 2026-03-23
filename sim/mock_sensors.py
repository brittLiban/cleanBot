from __future__ import annotations

from app.types import SensorSnapshot
from hardware.interfaces import SensorSystem
from sim.world import SimWorld


class MockSensorSystem(SensorSystem):
    def __init__(self, world: SimWorld) -> None:
        self._world = world

    def read(self) -> SensorSnapshot:
        return SensorSnapshot(
            pose=self._world.robot_pose,
            edge_ahead=self._world.edge_ahead(),
            obstacle_ahead=self._world.obstacle_ahead(),
            bumper_triggered=self._world.consume_bumper_trigger(),
            left_blocked=self._world.left_blocked(),
            right_blocked=self._world.right_blocked(),
        )
