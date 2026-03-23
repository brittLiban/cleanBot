from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

Coordinate = tuple[int, int]


class Heading(Enum):
    NORTH = "N"
    EAST = "E"
    SOUTH = "S"
    WEST = "W"

    @property
    def vector(self) -> Coordinate:
        return {
            Heading.NORTH: (0, -1),
            Heading.EAST: (1, 0),
            Heading.SOUTH: (0, 1),
            Heading.WEST: (-1, 0),
        }[self]

    def turn_left(self) -> "Heading":
        order = [Heading.NORTH, Heading.WEST, Heading.SOUTH, Heading.EAST]
        return order[(order.index(self) + 1) % len(order)]

    def turn_right(self) -> "Heading":
        order = [Heading.NORTH, Heading.EAST, Heading.SOUTH, Heading.WEST]
        return order[(order.index(self) + 1) % len(order)]

    def opposite(self) -> "Heading":
        return self.turn_left().turn_left()


class RobotState(Enum):
    IDLE = auto()
    RUNNING = auto()
    EDGE_RECOVERY = auto()
    OBSTACLE_AVOIDANCE = auto()


class CommandType(Enum):
    NO_OP = auto()
    MOVE_FORWARD = auto()
    TURN_LEFT = auto()
    TURN_RIGHT = auto()
    STOP = auto()


@dataclass(frozen=True)
class RobotPose:
    x: int
    y: int
    heading: Heading

    @property
    def cell(self) -> Coordinate:
        return (self.x, self.y)

    def moved_forward(self) -> "RobotPose":
        dx, dy = self.heading.vector
        return RobotPose(x=self.x + dx, y=self.y + dy, heading=self.heading)

    def with_heading(self, heading: Heading) -> "RobotPose":
        return RobotPose(x=self.x, y=self.y, heading=heading)


@dataclass(frozen=True)
class SensorSnapshot:
    pose: RobotPose
    edge_ahead: bool
    obstacle_ahead: bool
    bumper_triggered: bool
    left_blocked: bool
    right_blocked: bool


@dataclass(frozen=True)
class MotionCommand:
    command_type: CommandType
    label: str


@dataclass(frozen=True)
class PumpCommand:
    enabled: bool

    @property
    def label(self) -> str:
        return "PUMP_ON" if self.enabled else "PUMP_OFF"


@dataclass(frozen=True)
class CoverageStats:
    cleaned_cells: int
    total_cleanable_cells: int

    @property
    def coverage_percent(self) -> float:
        if self.total_cleanable_cells == 0:
            return 0.0
        return (self.cleaned_cells / self.total_cleanable_cells) * 100.0


@dataclass(frozen=True)
class RuntimeStatus:
    state: RobotState
    pose: RobotPose
    current_command: str
    coverage_percent: float
    pump_enabled: bool
