from __future__ import annotations

from app.types import CommandType, MotionCommand
from hardware.interfaces import MotorController
from sim.world import SimWorld


class MockMotorController(MotorController):
    def __init__(self, world: SimWorld) -> None:
        self._world = world

    def execute(self, command: MotionCommand) -> None:
        if command.command_type is CommandType.NO_OP:
            self._world.mark_current_cell_if_cleaning()
            return

        if command.command_type is CommandType.STOP:
            self._world.mark_current_cell_if_cleaning()
            return

        if command.command_type is CommandType.TURN_LEFT:
            self._world.turn_left()
        elif command.command_type is CommandType.TURN_RIGHT:
            self._world.turn_right()
        elif command.command_type is CommandType.MOVE_FORWARD:
            self._world.move_forward()

        self._world.mark_current_cell_if_cleaning()
