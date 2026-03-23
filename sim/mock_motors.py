from __future__ import annotations

from app.types import MotionProgress, MotionRequest
from hardware.interfaces import DriveBase
from sim.world import SimWorld


class MockDriveBase(DriveBase):
    def __init__(self, world: SimWorld) -> None:
        self._world = world

    def submit(self, request: MotionRequest) -> None:
        self._world.submit_motion(request)

    def stop(self) -> None:
        self._world.stop_motion()

    def status(self) -> MotionProgress:
        return self._world.motion_progress()
