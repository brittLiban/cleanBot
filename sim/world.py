from __future__ import annotations

from dataclasses import dataclass, field

from app.types import CoverageStats, Heading, RobotPose


@dataclass
class SimWorld:
    width: int
    height: int
    obstacles: set[tuple[int, int]]
    robot_pose: RobotPose
    cleaned_cells: set[tuple[int, int]] = field(default_factory=set)
    pump_enabled: bool = False
    _bumper_triggered: bool = False

    def __post_init__(self) -> None:
        if not self.in_bounds(self.robot_pose.x, self.robot_pose.y):
            raise ValueError("Robot start pose must be within the world bounds.")
        if self.robot_pose.cell in self.obstacles:
            raise ValueError("Robot start pose cannot be on an obstacle.")
        self.mark_current_cell_if_cleaning()

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_obstacle(self, cell: tuple[int, int]) -> bool:
        return cell in self.obstacles

    def is_blocked(self, cell: tuple[int, int]) -> bool:
        x, y = cell
        return not self.in_bounds(x, y) or self.is_obstacle(cell)

    def cell_in_direction(self, heading: Heading) -> tuple[int, int]:
        dx, dy = heading.vector
        return (self.robot_pose.x + dx, self.robot_pose.y + dy)

    def edge_ahead(self) -> bool:
        return not self.in_bounds(*self.cell_in_direction(self.robot_pose.heading))

    def obstacle_ahead(self) -> bool:
        next_cell = self.cell_in_direction(self.robot_pose.heading)
        return self.in_bounds(*next_cell) and self.is_obstacle(next_cell)

    def left_blocked(self) -> bool:
        return self.is_blocked(self.cell_in_direction(self.robot_pose.heading.turn_left()))

    def right_blocked(self) -> bool:
        return self.is_blocked(self.cell_in_direction(self.robot_pose.heading.turn_right()))

    def turn_left(self) -> None:
        self.robot_pose = self.robot_pose.with_heading(self.robot_pose.heading.turn_left())
        self._bumper_triggered = False

    def turn_right(self) -> None:
        self.robot_pose = self.robot_pose.with_heading(self.robot_pose.heading.turn_right())
        self._bumper_triggered = False

    def move_forward(self) -> None:
        next_pose = self.robot_pose.moved_forward()
        if self.is_blocked(next_pose.cell):
            self._bumper_triggered = True
            return
        self.robot_pose = next_pose
        self._bumper_triggered = False

    def set_pump(self, enabled: bool) -> None:
        self.pump_enabled = enabled

    def mark_current_cell_if_cleaning(self) -> None:
        if self.pump_enabled and self.robot_pose.cell not in self.obstacles:
            self.cleaned_cells.add(self.robot_pose.cell)

    def consume_bumper_trigger(self) -> bool:
        triggered = self._bumper_triggered
        self._bumper_triggered = False
        return triggered

    def coverage_stats(self) -> CoverageStats:
        total_cleanable = (self.width * self.height) - len(self.obstacles)
        cleaned = len(self.cleaned_cells)
        return CoverageStats(cleaned_cells=cleaned, total_cleanable_cells=total_cleanable)
