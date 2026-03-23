from __future__ import annotations

from dataclasses import dataclass, field

from app.types import CommandType, CoverageStats, MotionPhase, MotionProgress, MotionRequest, RawSensorFrame, RobotPose


@dataclass
class SimMotionState:
    request: MotionRequest
    elapsed_ticks: int = 0
    encoder_ticks: int = 0
    stalled_ticks: int = 0
    timed_out: bool = False


@dataclass
class SimWorld:
    width: int
    height: int
    obstacles: set[tuple[int, int]]
    robot_pose: RobotPose
    cleaned_cells: set[tuple[int, int]] = field(default_factory=set)
    pump_enabled: bool = False
    sensor_ok: bool = True
    sensor_stale: bool = False
    force_stall: bool = False
    inject_bumper_left_once: bool = False
    inject_bumper_right_once: bool = False
    inject_sensor_stale_once: bool = False
    tick: int = 0
    left_encoder_count: int = 0
    right_encoder_count: int = 0
    left_encoder_delta: int = 0
    right_encoder_delta: int = 0
    _active_motion: SimMotionState | None = None
    _last_progress: MotionProgress = field(default_factory=MotionProgress.idle_progress)
    _bumper_left: bool = False
    _bumper_right: bool = False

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

    def cell_in_direction(self, heading) -> tuple[int, int]:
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

    def submit_motion(self, request: MotionRequest) -> None:
        self._active_motion = SimMotionState(request=request)
        self._last_progress = MotionProgress(
            request=request,
            phase=MotionPhase.IN_PROGRESS,
            elapsed_ticks=0,
            encoder_ticks=0,
            stalled_ticks=0,
            timed_out=False,
        )

    def stop_motion(self) -> None:
        request = self._active_motion.request if self._active_motion is not None else self._last_progress.request
        self._active_motion = None
        self._last_progress = MotionProgress(
            request=request,
            phase=MotionPhase.STOPPED,
            elapsed_ticks=0 if request is None else self._last_progress.elapsed_ticks,
            encoder_ticks=0 if request is None else self._last_progress.encoder_ticks,
            stalled_ticks=0 if request is None else self._last_progress.stalled_ticks,
            timed_out=False,
        )

    def motion_progress(self) -> MotionProgress:
        return self._last_progress

    def set_pump(self, enabled: bool) -> None:
        self.pump_enabled = enabled
        self.mark_current_cell_if_cleaning()

    def mark_current_cell_if_cleaning(self) -> None:
        if self.pump_enabled and self.robot_pose.cell not in self.obstacles:
            self.cleaned_cells.add(self.robot_pose.cell)

    def advance_tick(self) -> None:
        self.tick += 1
        self.left_encoder_delta = 0
        self.right_encoder_delta = 0
        self._bumper_left = False
        self._bumper_right = False

        if self.inject_bumper_left_once:
            self._bumper_left = True
            self.inject_bumper_left_once = False
        if self.inject_bumper_right_once:
            self._bumper_right = True
            self.inject_bumper_right_once = False
        if self.inject_sensor_stale_once:
            self.sensor_stale = True
            self.inject_sensor_stale_once = False

        if self._active_motion is None:
            return

        motion = self._active_motion
        motion.elapsed_ticks += 1

        if self.force_stall:
            motion.stalled_ticks += 1
        else:
            self._apply_encoder_delta(motion.request.command_type)
            motion.encoder_ticks += 1
            motion.stalled_ticks = 0

        if motion.elapsed_ticks >= motion.request.timeout_ticks:
            motion.timed_out = True
            self._active_motion = None
            self._last_progress = MotionProgress(
                request=motion.request,
                phase=MotionPhase.STOPPED,
                elapsed_ticks=motion.elapsed_ticks,
                encoder_ticks=motion.encoder_ticks,
                stalled_ticks=motion.stalled_ticks,
                timed_out=True,
            )
            return

        if motion.encoder_ticks >= motion.request.expected_ticks:
            self._complete_motion(motion)
            return

        self._last_progress = MotionProgress(
            request=motion.request,
            phase=MotionPhase.IN_PROGRESS,
            elapsed_ticks=motion.elapsed_ticks,
            encoder_ticks=motion.encoder_ticks,
            stalled_ticks=motion.stalled_ticks,
            timed_out=False,
        )

    def build_raw_sensor_frame(self) -> RawSensorFrame:
        return RawSensorFrame(
            timestamp=self.tick,
            left_encoder_count=self.left_encoder_count,
            right_encoder_count=self.right_encoder_count,
            left_encoder_delta=self.left_encoder_delta,
            right_encoder_delta=self.right_encoder_delta,
            cliff_left=self.edge_ahead(),
            cliff_right=self.edge_ahead(),
            bumper_left=self._bumper_left,
            bumper_right=self._bumper_right,
            obstacle_ahead_hint=self.obstacle_ahead(),
            left_blocked_hint=self.left_blocked(),
            right_blocked_hint=self.right_blocked(),
            sensor_ok=self.sensor_ok,
            sensor_stale=self.sensor_stale,
        )

    def coverage_stats(self) -> CoverageStats:
        total_cleanable = (self.width * self.height) - len(self.obstacles)
        return CoverageStats(
            cleaned_cells=len(self.cleaned_cells),
            total_cleanable_cells=total_cleanable,
        )

    def _apply_encoder_delta(self, command_type: CommandType) -> None:
        if command_type is CommandType.MOVE_FORWARD:
            self.left_encoder_count += 1
            self.right_encoder_count += 1
            self.left_encoder_delta = 1
            self.right_encoder_delta = 1
            return

        if command_type is CommandType.TURN_LEFT:
            self.left_encoder_count -= 1
            self.right_encoder_count += 1
            self.left_encoder_delta = -1
            self.right_encoder_delta = 1
            return

        if command_type is CommandType.TURN_RIGHT:
            self.left_encoder_count += 1
            self.right_encoder_count -= 1
            self.left_encoder_delta = 1
            self.right_encoder_delta = -1

    def _complete_motion(self, motion: SimMotionState) -> None:
        request = motion.request
        if request.command_type is CommandType.MOVE_FORWARD:
            next_pose = self.robot_pose.moved_forward()
            if not self.in_bounds(*next_pose.cell):
                self._last_progress = MotionProgress(
                    request=request,
                    phase=MotionPhase.STOPPED,
                    elapsed_ticks=motion.elapsed_ticks,
                    encoder_ticks=motion.encoder_ticks,
                    stalled_ticks=motion.stalled_ticks,
                    timed_out=False,
                )
                self._active_motion = None
                return
            if self.is_obstacle(next_pose.cell):
                self._bumper_left = True
                self._bumper_right = True
                self._last_progress = MotionProgress(
                    request=request,
                    phase=MotionPhase.STOPPED,
                    elapsed_ticks=motion.elapsed_ticks,
                    encoder_ticks=motion.encoder_ticks,
                    stalled_ticks=motion.stalled_ticks,
                    timed_out=False,
                )
                self._active_motion = None
                return
            self.robot_pose = next_pose
        elif request.command_type is CommandType.TURN_LEFT:
            self.robot_pose = self.robot_pose.with_heading(self.robot_pose.heading.turn_left())
        elif request.command_type is CommandType.TURN_RIGHT:
            self.robot_pose = self.robot_pose.with_heading(self.robot_pose.heading.turn_right())

        self.mark_current_cell_if_cleaning()
        self._active_motion = None
        self._last_progress = MotionProgress(
            request=request,
            phase=MotionPhase.COMPLETED,
            elapsed_ticks=motion.elapsed_ticks,
            encoder_ticks=motion.encoder_ticks,
            stalled_ticks=motion.stalled_ticks,
            timed_out=False,
        )
