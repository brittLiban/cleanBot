from __future__ import annotations

from typing import Callable, Protocol

from app.types import RobotState, RuntimeStatus, SensorSnapshot
from core.commands import CommandBatch, pump_off, stop_motion
from core.controller import RobotController
from core.safety import SafetyManager
from core.state_machine import RobotStateMachine
from hardware.interfaces import SensorSystem
from telemetry.logger import EventLogger, NullLogger


class SkillBehavior(Protocol):
    is_complete: bool

    def reset(self, initial_snapshot: SensorSnapshot) -> None:
        """Prepare the skill for a new run."""

    def next_commands(self, snapshot: SensorSnapshot, state: RobotState) -> CommandBatch:
        """Return the next command batch for the robot."""


class RobotRuntime:
    """Logic-only runtime that can operate on simulated or real hardware backends."""

    def __init__(
        self,
        sensor_system: SensorSystem,
        controller: RobotController,
        safety_manager: SafetyManager,
        state_machine: RobotStateMachine,
        skill: SkillBehavior,
        coverage_provider: Callable[[], float] | None = None,
        telemetry: EventLogger | None = None,
    ) -> None:
        self._sensor_system = sensor_system
        self._controller = controller
        self._safety_manager = safety_manager
        self._state_machine = state_machine
        self._skill = skill
        self._coverage_provider = coverage_provider or (lambda: 0.0)
        self._telemetry = telemetry or NullLogger()
        self._started = False

    def start(self) -> None:
        if self._started:
            return

        initial_snapshot = self._sensor_system.read()
        self._skill.reset(initial_snapshot)
        self._state_machine.start()
        self._started = True
        self._telemetry.info("Robot runtime started")

    def step(self) -> RuntimeStatus:
        if not self._started:
            self.start()

        pre_command_snapshot = self._sensor_system.read()

        if self._skill.is_complete:
            self._state_machine.stop()
            self._controller.execute(
                CommandBatch(motion=stop_motion("STOP"), pump=pump_off(), note="COMPLETE")
            )
            post_command_snapshot = self._sensor_system.read()
            return self._build_status(post_command_snapshot)

        state = self._state_machine.update(pre_command_snapshot)
        commands = self._skill.next_commands(pre_command_snapshot, state)
        safe_commands = self._safety_manager.validate(commands, pre_command_snapshot)
        self._controller.execute(safe_commands)
        post_command_snapshot = self._sensor_system.read()

        if self._skill.is_complete:
            self._state_machine.stop()

        return self._build_status(post_command_snapshot)

    def _build_status(self, snapshot: SensorSnapshot) -> RuntimeStatus:
        return RuntimeStatus(
            state=self._state_machine.state,
            pose=snapshot.pose,
            current_command=self._controller.last_command,
            coverage_percent=self._coverage_provider(),
            pump_enabled=self._controller.pump_enabled,
        )
