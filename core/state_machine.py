from __future__ import annotations

from app.types import RobotState, SensorSnapshot


class RobotStateMachine:
    """Minimal runtime state machine for countertop cleaning."""

    def __init__(self) -> None:
        self.state = RobotState.IDLE

    def start(self) -> None:
        self.state = RobotState.RUNNING

    def stop(self) -> None:
        self.state = RobotState.IDLE

    def update(self, snapshot: SensorSnapshot) -> RobotState:
        if self.state is RobotState.IDLE:
            return self.state

        if snapshot.edge_ahead:
            self.state = RobotState.EDGE_RECOVERY
        elif snapshot.obstacle_ahead or snapshot.bumper_triggered:
            self.state = RobotState.OBSTACLE_AVOIDANCE
        else:
            self.state = RobotState.RUNNING

        return self.state
