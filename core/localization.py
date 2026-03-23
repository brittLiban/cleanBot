from __future__ import annotations

from app.types import CommandType, MotionProgress, PoseEstimate, RobotPose


class LocalizationEngine:
    """Maintain a discrete pose estimate from completed closed-loop motions."""

    def __init__(self, initial_pose: RobotPose) -> None:
        self._initial_pose = initial_pose
        self.pose = PoseEstimate.from_pose(initial_pose)
        self._last_applied_request_id: int | None = None

    def reset(self) -> None:
        self.pose = PoseEstimate.from_pose(self._initial_pose)
        self._last_applied_request_id = None

    def update(self, progress: MotionProgress, sensor_ok: bool) -> PoseEstimate:
        confidence = 1.0 if sensor_ok else 0.0
        self.pose = PoseEstimate(
            x=self.pose.x,
            y=self.pose.y,
            heading=self.pose.heading,
            confidence=confidence,
        )

        request = progress.request
        if request is None or not progress.completed:
            return self.pose

        if request.request_id == self._last_applied_request_id:
            return self.pose

        if request.command_type is CommandType.MOVE_FORWARD:
            self.pose = self.pose.moved_forward()
        elif request.command_type is CommandType.TURN_LEFT:
            self.pose = self.pose.with_heading(self.pose.heading.turn_left())
        elif request.command_type is CommandType.TURN_RIGHT:
            self.pose = self.pose.with_heading(self.pose.heading.turn_right())

        self._last_applied_request_id = request.request_id
        return self.pose
