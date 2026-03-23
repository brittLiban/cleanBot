from __future__ import annotations

from dataclasses import replace

from app.types import CommandType, MotionProgress, NavigationSnapshot, RawSensorFrame, SafetyStatus
from core.commands import CommandBatch, stop_motion


class SafetySupervisor:
    """Latch safety events and enforce stop authority above skill output."""

    def __init__(self) -> None:
        self._cliff_latched = False
        self._bumper_latched = False
        self._recent_cliff_event = False
        self._recent_bumper_event = False

    def evaluate(self, raw_frame: RawSensorFrame, motion_progress: MotionProgress) -> SafetyStatus:
        if raw_frame.bumper_left or raw_frame.bumper_right:
            self._bumper_latched = True
            self._recent_bumper_event = True

        moving_forward = (
            motion_progress.active
            and motion_progress.request is not None
            and motion_progress.request.command_type is CommandType.MOVE_FORWARD
        )
        if moving_forward and (raw_frame.cliff_left or raw_frame.cliff_right):
            self._cliff_latched = True
            self._recent_cliff_event = True

        if raw_frame.sensor_stale or not raw_frame.sensor_ok:
            return SafetyStatus.SENSOR_STALE
        if self._cliff_latched:
            return SafetyStatus.CLIFF_LATCHED
        if self._bumper_latched:
            return SafetyStatus.BUMPER_LATCHED
        return SafetyStatus.CLEAR

    def should_stop(self, status: SafetyStatus) -> bool:
        return status is not SafetyStatus.CLEAR

    def clear_recoverable_latches(self) -> None:
        self._cliff_latched = False
        self._bumper_latched = False

    def event_flags(self) -> tuple[bool, bool]:
        return self._recent_cliff_event, self._recent_bumper_event

    def consume_recent_events(self) -> None:
        self._recent_cliff_event = False
        self._recent_bumper_event = False

    def validate(self, commands: CommandBatch, snapshot: NavigationSnapshot) -> CommandBatch:
        moving_forward = commands.motion.command_type is CommandType.MOVE_FORWARD
        unsafe_forward = (
            snapshot.edge_ahead
            or snapshot.obstacle_ahead
            or snapshot.bumper_triggered
            or snapshot.safety_status is not SafetyStatus.CLEAR
        )

        if moving_forward and unsafe_forward:
            return replace(commands, motion=stop_motion("SAFETY_STOP"), note="SAFETY_BLOCKED")

        return commands
