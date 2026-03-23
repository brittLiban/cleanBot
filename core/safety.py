from __future__ import annotations

from dataclasses import replace

from app.types import CommandType, SensorSnapshot
from core.commands import CommandBatch, stop_motion


class SafetyManager:
    """Central place for blocking unsafe commands before hardware executes them."""

    def validate(self, commands: CommandBatch, snapshot: SensorSnapshot) -> CommandBatch:
        moving_forward = commands.motion.command_type is CommandType.MOVE_FORWARD
        unsafe_forward = snapshot.edge_ahead or snapshot.obstacle_ahead or snapshot.bumper_triggered

        if moving_forward and unsafe_forward:
            return replace(commands, motion=stop_motion("SAFETY_STOP"), note="SAFETY_BLOCKED")

        return commands
