from __future__ import annotations

from dataclasses import dataclass, field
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
    SAFETY_STOP = auto()
    FAULT = auto()


class CommandType(Enum):
    NO_OP = auto()
    MOVE_FORWARD = auto()
    TURN_LEFT = auto()
    TURN_RIGHT = auto()
    STOP = auto()


class MotionPhase(Enum):
    IDLE = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    STOPPED = auto()


class SafetyStatus(Enum):
    CLEAR = auto()
    CLIFF_LATCHED = auto()
    BUMPER_LATCHED = auto()
    SENSOR_STALE = auto()


class FaultCode(Enum):
    BUMPER_HIT = auto()
    CLIFF_DETECTED = auto()
    MOTION_TIMEOUT = auto()
    STALL_DETECTED = auto()
    SENSOR_STALE = auto()
    POSE_UNCERTAIN = auto()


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
class PoseEstimate:
    x: int
    y: int
    heading: Heading
    confidence: float = 1.0

    @property
    def cell(self) -> Coordinate:
        return (self.x, self.y)

    @classmethod
    def from_pose(cls, pose: RobotPose, confidence: float = 1.0) -> "PoseEstimate":
        return cls(x=pose.x, y=pose.y, heading=pose.heading, confidence=confidence)

    def moved_forward(self) -> "PoseEstimate":
        dx, dy = self.heading.vector
        return PoseEstimate(
            x=self.x + dx,
            y=self.y + dy,
            heading=self.heading,
            confidence=self.confidence,
        )

    def with_heading(self, heading: Heading) -> "PoseEstimate":
        return PoseEstimate(x=self.x, y=self.y, heading=heading, confidence=self.confidence)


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
class MotionRequest:
    request_id: int
    command_type: CommandType
    label: str
    expected_ticks: int
    timeout_ticks: int


@dataclass(frozen=True)
class MotionProgress:
    request: MotionRequest | None
    phase: MotionPhase
    elapsed_ticks: int = 0
    encoder_ticks: int = 0
    stalled_ticks: int = 0
    timed_out: bool = False

    @property
    def active(self) -> bool:
        return self.phase is MotionPhase.IN_PROGRESS

    @property
    def completed(self) -> bool:
        return self.phase is MotionPhase.COMPLETED

    @property
    def idle(self) -> bool:
        return self.phase is MotionPhase.IDLE

    @property
    def summary(self) -> str:
        if self.request is None:
            return "IDLE"
        return (
            f"{self.request.label} {self.phase.name} "
            f"({self.encoder_ticks}/{self.request.expected_ticks})"
        )

    @classmethod
    def idle_progress(cls) -> "MotionProgress":
        return cls(request=None, phase=MotionPhase.IDLE)


@dataclass(frozen=True)
class RawSensorFrame:
    timestamp: int
    left_encoder_count: int
    right_encoder_count: int
    left_encoder_delta: int
    right_encoder_delta: int
    cliff_left: bool
    cliff_right: bool
    bumper_left: bool
    bumper_right: bool
    obstacle_ahead_hint: bool = False
    left_blocked_hint: bool = False
    right_blocked_hint: bool = False
    sensor_ok: bool = True
    sensor_stale: bool = False


@dataclass(frozen=True)
class FaultRecord:
    code: FaultCode
    message: str
    timestamp: int


@dataclass(frozen=True)
class NavigationSnapshot:
    pose: PoseEstimate
    edge_ahead: bool
    obstacle_ahead: bool
    bumper_triggered: bool
    left_blocked: bool
    right_blocked: bool
    motion_progress: MotionProgress
    safety_status: SafetyStatus
    active_fault: FaultRecord | None

    @property
    def pose_confidence(self) -> float:
        return self.pose.confidence


SensorSnapshot = NavigationSnapshot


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
    pose: PoseEstimate
    current_command: str
    coverage_percent: float
    pump_enabled: bool
    motion_progress: MotionProgress = field(default_factory=MotionProgress.idle_progress)
    safety_status: SafetyStatus = SafetyStatus.CLEAR
    active_fault: FaultRecord | None = None

    @property
    def pose_confidence(self) -> float:
        return self.pose.confidence
