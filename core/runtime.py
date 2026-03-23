from __future__ import annotations

from typing import Callable, Protocol

from app.types import NavigationSnapshot, RawSensorFrame, RobotPose, RobotState, RuntimeStatus, SafetyStatus
from core.commands import CommandBatch, pump_off, stop_motion
from core.controller import RobotController
from core.faults import FaultManager
from core.localization import LocalizationEngine
from core.safety import SafetySupervisor
from core.state_machine import RobotStateMachine
from hardware.interfaces import SensorSystem
from telemetry.logger import EventLogger, NullLogger


class SkillBehavior(Protocol):
    is_complete: bool

    def reset(self, initial_snapshot: NavigationSnapshot) -> None:
        """Prepare the skill for a new run."""

    def next_commands(self, snapshot: NavigationSnapshot, state: RobotState) -> CommandBatch:
        """Return the next command batch for the robot."""


class RobotRuntime:
    """Logic-only runtime that can operate on simulated or real hardware backends."""

    def __init__(
        self,
        sensor_system: SensorSystem,
        controller: RobotController,
        safety_manager: SafetySupervisor,
        fault_manager: FaultManager,
        localization_engine: LocalizationEngine,
        state_machine: RobotStateMachine,
        skill: SkillBehavior,
        initial_pose: RobotPose,
        coverage_provider: Callable[[], float] | None = None,
        telemetry: EventLogger | None = None,
    ) -> None:
        self._sensor_system = sensor_system
        self._controller = controller
        self._safety_manager = safety_manager
        self._fault_manager = fault_manager
        self._localization = localization_engine
        self._state_machine = state_machine
        self._skill = skill
        self._initial_pose = initial_pose
        self._coverage_provider = coverage_provider or (lambda: 0.0)
        self._telemetry = telemetry or NullLogger()
        self._started = False

    def start(self) -> None:
        if self._started:
            return

        self._localization.reset()
        initial_navigation = self._navigation_snapshot(self._sensor_system.read_raw())
        self._skill.reset(initial_navigation)
        self._state_machine.start()
        self._started = True
        self._telemetry.info("Robot runtime started")

    def step(self) -> RuntimeStatus:
        if not self._started:
            self.start()

        raw_frame = self._sensor_system.read_raw()
        navigation = self._navigation_snapshot(raw_frame)
        state = self._state_machine.update(navigation)

        if state in {RobotState.SAFETY_STOP, RobotState.FAULT}:
            self._controller.emergency_stop(note=state.name, disable_pump=True)
            if state is RobotState.SAFETY_STOP and not self._controller.motion_progress().active:
                self._safety_manager.clear_recoverable_latches()
            return self._build_status(navigation)

        progress = self._controller.motion_progress()
        if progress.active:
            return self._build_status(navigation)

        if self._skill.is_complete:
            self._state_machine.stop()
            self._controller.execute(
                CommandBatch(motion=stop_motion("STOP"), pump=pump_off(), note="COMPLETE")
            )
            final_navigation = self._navigation_snapshot(raw_frame)
            return self._build_status(final_navigation)

        commands = self._skill.next_commands(navigation, state)
        safe_commands = self._safety_manager.validate(commands, navigation)
        self._controller.execute(safe_commands)
        self._safety_manager.consume_recent_events()

        final_navigation = self._navigation_snapshot(raw_frame)
        if self._skill.is_complete:
            self._state_machine.stop()

        return self._build_status(final_navigation)

    def reset_faults(self) -> None:
        self._fault_manager.clear()
        self._safety_manager.clear_recoverable_latches()
        self._safety_manager.consume_recent_events()
        self._state_machine.clear_fault()
        self._localization.reset()
        self._skill.reset(self._navigation_snapshot(self._sensor_system.read_raw()))

    def _navigation_snapshot(self, raw_frame: RawSensorFrame) -> NavigationSnapshot:
        progress = self._controller.motion_progress()
        safety_status = self._safety_manager.evaluate(raw_frame, progress)
        pose = self._localization.update(progress, sensor_ok=(raw_frame.sensor_ok and not raw_frame.sensor_stale))
        fault = self._fault_manager.evaluate(raw_frame, progress, safety_status, pose)
        recent_cliff, recent_bumper = self._safety_manager.event_flags()

        return NavigationSnapshot(
            pose=pose,
            edge_ahead=raw_frame.cliff_left or raw_frame.cliff_right or recent_cliff,
            obstacle_ahead=raw_frame.obstacle_ahead_hint or recent_bumper,
            bumper_triggered=recent_bumper,
            left_blocked=raw_frame.left_blocked_hint,
            right_blocked=raw_frame.right_blocked_hint,
            motion_progress=progress,
            safety_status=safety_status,
            active_fault=fault,
        )

    def _build_status(self, snapshot: NavigationSnapshot) -> RuntimeStatus:
        return RuntimeStatus(
            state=self._state_machine.state,
            pose=snapshot.pose,
            current_command=self._controller.last_command,
            coverage_percent=self._coverage_provider(),
            pump_enabled=self._controller.pump_enabled,
            motion_progress=snapshot.motion_progress,
            safety_status=snapshot.safety_status,
            active_fault=snapshot.active_fault,
        )
