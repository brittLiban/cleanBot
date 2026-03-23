from __future__ import annotations

from app.types import Heading, MotionCommand
from core.commands import turn_left, turn_right


def choose_turn_toward_heading(current: Heading, desired: Heading) -> MotionCommand:
    if current.turn_right() is desired:
        return turn_right()
    return turn_left()
