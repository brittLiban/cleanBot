from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from app.types import Heading, MotionCommand, RobotState, SensorSnapshot
from core.commands import CommandBatch, move_forward, pump_off, pump_on, stop_motion, turn_left, turn_right
from skills.counter_cleaning.cleaning_logic import choose_turn_toward_heading
from skills.counter_cleaning.planner import CounterCleaningPlanner


@dataclass
class CounterCleaningSkill:
    width: int
    height: int
    planner: CounterCleaningPlanner = field(init=False)
    is_complete: bool = field(default=False, init=False)
    _pending_motions: deque[MotionCommand] = field(default_factory=deque, init=False)
    _pending_note: str = field(default="", init=False)
    _avoidance_plan: "ObstacleAvoidancePlan | None" = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.planner = CounterCleaningPlanner(self.width, self.height)

    def reset(self, initial_snapshot: SensorSnapshot) -> None:
        self.is_complete = False
        self._pending_motions.clear()
        self._pending_note = ""
        self._avoidance_plan = None

    def next_commands(self, snapshot: SensorSnapshot, state: RobotState) -> CommandBatch:
        if self.is_complete:
            return CommandBatch(motion=stop_motion("STOP"), pump=pump_off(), note="COMPLETE")

        if self._avoidance_plan is not None:
            return self._continue_obstacle_avoidance(snapshot)

        if self._pending_motions:
            motion = self._pending_motions.popleft()
            note = self._pending_note
            if not self._pending_motions:
                self._pending_note = ""
            return CommandBatch(motion=motion, pump=pump_on(), note=note)

        if state is RobotState.EDGE_RECOVERY:
            return self._queue_edge_recovery(snapshot)

        if state is RobotState.OBSTACLE_AVOIDANCE:
            return self._queue_obstacle_avoidance(snapshot)

        return self._running_step(snapshot)

    def _running_step(self, snapshot: SensorSnapshot) -> CommandBatch:
        desired_heading = self.planner.sweep_heading_for_row(snapshot.pose.y)
        if snapshot.pose.heading is not desired_heading:
            motion = choose_turn_toward_heading(snapshot.pose.heading, desired_heading)
            return CommandBatch(motion=motion, pump=pump_on(), note="ALIGN_TO_SWEEP")

        if snapshot.edge_ahead and not self.planner.has_next_row(snapshot.pose.y):
            self.is_complete = True
            return CommandBatch(motion=stop_motion("STOP"), pump=pump_off(), note="COMPLETE")

        if not snapshot.edge_ahead and not snapshot.obstacle_ahead and not snapshot.bumper_triggered:
            return CommandBatch(motion=move_forward(), pump=pump_on(), note="SWEEP_FORWARD")

        return CommandBatch(motion=stop_motion("STOP"), pump=pump_on(), note="WAIT_FOR_RECOVERY")

    def _queue_edge_recovery(self, snapshot: SensorSnapshot) -> CommandBatch:
        if not self.planner.has_next_row(snapshot.pose.y):
            self.is_complete = True
            return CommandBatch(motion=stop_motion("STOP"), pump=pump_off(), note="COMPLETE")

        recovery_turn = turn_right() if snapshot.pose.heading is Heading.EAST else turn_left()
        self._pending_note = "EDGE_RECOVERY"
        self._pending_motions.extend(
            [
                recovery_turn,
                move_forward(),
                recovery_turn,
            ]
        )
        motion = self._pending_motions.popleft()
        return CommandBatch(motion=motion, pump=pump_on(), note=self._pending_note)

    def _queue_obstacle_avoidance(self, snapshot: SensorSnapshot) -> CommandBatch:
        side = self._pick_detour_side(snapshot)
        if side == "none":
            return self._queue_edge_recovery(snapshot)

        self._avoidance_plan = ObstacleAvoidancePlan(
            original_heading=snapshot.pose.heading,
            side=side,
            phase="turn_out",
            bypass_steps=0,
        )
        return self._continue_obstacle_avoidance(snapshot)

    @staticmethod
    def _pick_detour_side(snapshot: SensorSnapshot) -> str:
        if not snapshot.right_blocked:
            return "right"
        if not snapshot.left_blocked:
            return "left"
        return "none"

    def _continue_obstacle_avoidance(self, snapshot: SensorSnapshot) -> CommandBatch:
        if self._avoidance_plan is None:
            return CommandBatch(motion=stop_motion("STOP"), pump=pump_on(), note="OBSTACLE_AVOIDANCE")

        plan = self._avoidance_plan
        note = f"OBSTACLE_AVOIDANCE via {plan.side.upper()}"

        if plan.phase == "turn_out":
            plan.phase = "move_out"
            motion = turn_right() if plan.side == "right" else turn_left()
            return CommandBatch(motion=motion, pump=pump_on(), note=note)

        if plan.phase == "move_out":
            plan.phase = "turn_forward"
            return CommandBatch(motion=move_forward(), pump=pump_on(), note=note)

        if plan.phase == "turn_forward":
            plan.phase = "bypass"
            motion = turn_left() if plan.side == "right" else turn_right()
            return CommandBatch(motion=motion, pump=pump_on(), note=note)

        if plan.phase == "bypass":
            if plan.bypass_steps > 0 and self._return_side_open(snapshot, plan):
                plan.phase = "move_back"
                motion = turn_left() if plan.side == "right" else turn_right()
                return CommandBatch(motion=motion, pump=pump_on(), note=note)

            if snapshot.edge_ahead or snapshot.obstacle_ahead or snapshot.bumper_triggered:
                self._avoidance_plan = None
                return self._queue_edge_recovery(snapshot)

            plan.bypass_steps += 1
            return CommandBatch(motion=move_forward(), pump=pump_on(), note=note)

        if plan.phase == "move_back":
            plan.phase = "turn_resume"
            return CommandBatch(motion=move_forward(), pump=pump_on(), note=note)

        if plan.phase == "turn_resume":
            self._avoidance_plan = None
            motion = turn_right() if plan.side == "right" else turn_left()
            return CommandBatch(motion=motion, pump=pump_on(), note=note)

        self._avoidance_plan = None
        return CommandBatch(motion=stop_motion("STOP"), pump=pump_on(), note=note)

    @staticmethod
    def _return_side_open(snapshot: SensorSnapshot, plan: "ObstacleAvoidancePlan") -> bool:
        if plan.side == "right":
            return not snapshot.left_blocked
        return not snapshot.right_blocked


@dataclass
class ObstacleAvoidancePlan:
    original_heading: Heading
    side: str
    phase: str
    bypass_steps: int
