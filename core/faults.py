from __future__ import annotations

from app.types import FaultCode, FaultRecord, MotionProgress, PoseEstimate, RawSensorFrame, SafetyStatus


class FaultManager:
    """Track runtime faults that should block or surface autonomous behavior."""

    def __init__(self) -> None:
        self._active_fault: FaultRecord | None = None

    @property
    def active_fault(self) -> FaultRecord | None:
        return self._active_fault

    def clear(self) -> None:
        self._active_fault = None

    def evaluate(
        self,
        raw_frame: RawSensorFrame,
        motion_progress: MotionProgress,
        safety_status: SafetyStatus,
        pose: PoseEstimate,
    ) -> FaultRecord | None:
        next_fault: FaultRecord | None = None

        if raw_frame.sensor_stale or not raw_frame.sensor_ok:
            next_fault = FaultRecord(
                code=FaultCode.SENSOR_STALE,
                message="Critical sensor data is stale or invalid.",
                timestamp=raw_frame.timestamp,
            )
        elif motion_progress.timed_out:
            next_fault = FaultRecord(
                code=FaultCode.MOTION_TIMEOUT,
                message="Motion request exceeded its timeout window.",
                timestamp=raw_frame.timestamp,
            )
        elif motion_progress.active and motion_progress.stalled_ticks >= 2:
            next_fault = FaultRecord(
                code=FaultCode.STALL_DETECTED,
                message="Drive motion is active but encoder progress is stalled.",
                timestamp=raw_frame.timestamp,
            )
        elif pose.confidence < 0.5:
            next_fault = FaultRecord(
                code=FaultCode.POSE_UNCERTAIN,
                message="Pose confidence is below the safe autonomous threshold.",
                timestamp=raw_frame.timestamp,
            )
        elif safety_status is SafetyStatus.CLIFF_LATCHED:
            next_fault = FaultRecord(
                code=FaultCode.CLIFF_DETECTED,
                message="Cliff sensor triggered while drive motion was active.",
                timestamp=raw_frame.timestamp,
            )
        elif safety_status is SafetyStatus.BUMPER_LATCHED:
            next_fault = FaultRecord(
                code=FaultCode.BUMPER_HIT,
                message="Bumper sensor triggered during autonomous motion.",
                timestamp=raw_frame.timestamp,
            )

        self._active_fault = next_fault
        return self._active_fault
