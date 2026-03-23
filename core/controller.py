from __future__ import annotations

from core.commands import CommandBatch
from hardware.interfaces import MotorController, PumpController


class RobotController:
    """Dispatch validated commands to the currently configured hardware."""

    def __init__(self, motor_controller: MotorController, pump_controller: PumpController) -> None:
        self._motor_controller = motor_controller
        self._pump_controller = pump_controller
        self.last_command = "NO_OP"
        self.pump_enabled = False

    def execute(self, commands: CommandBatch) -> None:
        if commands.pump is not None:
            self._pump_controller.execute(commands.pump)
            self.pump_enabled = commands.pump.enabled

        self._motor_controller.execute(commands.motion)
        self.last_command = commands.summary
