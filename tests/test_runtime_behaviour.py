from __future__ import annotations

import unittest

from app.types import FaultCode, Heading, RobotPose, RobotState, SafetyStatus
from config import SimulationConfig
from sim.robot_runtime import SimulationRuntime


class RuntimeBehaviourTests(unittest.TestCase):
    def test_robot_stays_inside_world_and_recovers_from_edges(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=4,
                grid_height=2,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=(),
            )
        )

        states: list[RobotState] = []
        for _ in range(30):
            status = runtime.step()
            states.append(status.state)
            self.assertTrue(runtime.world.in_bounds(runtime.world.robot_pose.x, runtime.world.robot_pose.y))

        self.assertIn(RobotState.EDGE_RECOVERY, states)

    def test_robot_enters_obstacle_avoidance(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=6,
                grid_height=4,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=((2, 0),),
            )
        )

        states: list[RobotState] = []
        for _ in range(40):
            status = runtime.step()
            states.append(status.state)
            self.assertTrue(runtime.world.in_bounds(runtime.world.robot_pose.x, runtime.world.robot_pose.y))
            self.assertNotIn(runtime.world.robot_pose.cell, runtime.world.obstacles)

        self.assertIn(RobotState.OBSTACLE_AVOIDANCE, states)

    def test_headless_run_reaches_full_coverage(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=8,
                grid_height=4,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=((3, 1), (5, 2)),
            )
        )

        status = None
        for _ in range(500):
            status = runtime.step()
            if status.state is RobotState.IDLE:
                break

        self.assertIsNotNone(status)
        assert status is not None
        self.assertEqual(status.state, RobotState.IDLE)
        self.assertAlmostEqual(status.coverage_percent, 100.0)

    def test_bumper_hit_triggers_safety_stop(self) -> None:
        runtime = SimulationRuntime(
            SimulationConfig(
                grid_width=5,
                grid_height=3,
                cell_size=20,
                fps=30,
                start_pose=RobotPose(0, 0, Heading.EAST),
                obstacles=((1, 0),),
            )
        )

        runtime.world.inject_bumper_left_once = True
        status = runtime.step()
        self.assertEqual(status.state, RobotState.SAFETY_STOP)
        self.assertEqual(status.safety_status, SafetyStatus.BUMPER_LATCHED)
        self.assertIsNotNone(status.active_fault)
        assert status.active_fault is not None
        self.assertEqual(status.active_fault.code, FaultCode.BUMPER_HIT)


if __name__ == "__main__":
    unittest.main()
