from __future__ import annotations

from app.types import CommandType, MotionProgress
from core.commands import CommandBatch
from core.commands import build_motion_request
from hardware.interfaces import DriveBase, PumpController


class RobotController:
    """Dispatch validated commands to the currently configured hardware."""

    def __init__(self, drive_base: DriveBase, pump_controller: PumpController) -> None:
        self._drive_base = drive_base
        self._pump_controller = pump_controller
        self.last_command = "NO_OP"
        self.pump_enabled = False
        self._request_counter = 0

    def motion_progress(self) -> MotionProgress:
        return self._drive_base.status()

    def execute(self, commands: CommandBatch) -> None:
        if commands.pump is not None:
            self._pump_controller.execute(commands.pump)
            self.pump_enabled = commands.pump.enabled

        if commands.motion.command_type is CommandType.STOP:
            self._drive_base.stop()
        else:
            request = build_motion_request(commands.motion, self._request_counter)
            if request is not None:
                self._drive_base.submit(request)
                self._request_counter += 1

        self.last_command = commands.summary

    def emergency_stop(self, note: str, disable_pump: bool = True) -> None:
        self._drive_base.stop()
        if disable_pump and self.pump_enabled:
            self._pump_controller.execute(commands := self._pump_off())
            self.pump_enabled = commands.enabled
        self.last_command = note

    @staticmethod
    def _pump_off():
        from core.commands import pump_off

        return pump_off()
