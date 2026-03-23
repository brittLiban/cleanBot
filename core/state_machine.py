from __future__ import annotations

from app.types import FaultCode, NavigationSnapshot, RobotState, SafetyStatus


class RobotStateMachine:
    """Minimal runtime state machine for countertop cleaning."""

    def __init__(self) -> None:
        self.state = RobotState.IDLE

    def start(self) -> None:
        self.state = RobotState.RUNNING

    def stop(self) -> None:
        self.state = RobotState.IDLE

    def clear_fault(self) -> None:
        self.state = RobotState.IDLE

    def update(self, snapshot: NavigationSnapshot) -> RobotState:
        if self.state is RobotState.IDLE:
            return self.state

        if snapshot.active_fault and snapshot.active_fault.code in {
            FaultCode.MOTION_TIMEOUT,
            FaultCode.STALL_DETECTED,
            FaultCode.SENSOR_STALE,
            FaultCode.POSE_UNCERTAIN,
        }:
            self.state = RobotState.FAULT
        elif snapshot.safety_status is not SafetyStatus.CLEAR:
            self.state = RobotState.SAFETY_STOP
        elif snapshot.edge_ahead:
            self.state = RobotState.EDGE_RECOVERY
        elif snapshot.obstacle_ahead or snapshot.bumper_triggered:
            self.state = RobotState.OBSTACLE_AVOIDANCE
        else:
            self.state = RobotState.RUNNING

        return self.state
