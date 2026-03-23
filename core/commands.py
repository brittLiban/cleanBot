from __future__ import annotations

from dataclasses import dataclass, field

from app.types import CommandType, MotionCommand, PumpCommand


def no_op_motion() -> MotionCommand:
    return MotionCommand(command_type=CommandType.NO_OP, label="NO_OP")


def stop_motion(label: str = "STOP") -> MotionCommand:
    return MotionCommand(command_type=CommandType.STOP, label=label)


def move_forward() -> MotionCommand:
    return MotionCommand(command_type=CommandType.MOVE_FORWARD, label="MOVE_FORWARD")


def turn_left() -> MotionCommand:
    return MotionCommand(command_type=CommandType.TURN_LEFT, label="TURN_LEFT")


def turn_right() -> MotionCommand:
    return MotionCommand(command_type=CommandType.TURN_RIGHT, label="TURN_RIGHT")


def pump_on() -> PumpCommand:
    return PumpCommand(enabled=True)


def pump_off() -> PumpCommand:
    return PumpCommand(enabled=False)


@dataclass(frozen=True)
class CommandBatch:
    motion: MotionCommand = field(default_factory=no_op_motion)
    pump: PumpCommand | None = None
    note: str = ""

    @property
    def summary(self) -> str:
        parts: list[str] = []
        if self.motion.command_type is not CommandType.NO_OP:
            parts.append(self.motion.label)
        if self.pump is not None:
            parts.append(self.pump.label)
        if self.note:
            parts.append(self.note)
        if not parts:
            return "NO_OP"
        return " | ".join(parts)
