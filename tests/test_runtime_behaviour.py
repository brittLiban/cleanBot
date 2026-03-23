from __future__ import annotations

import unittest

from app.types import Heading, RobotPose, RobotState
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
        for _ in range(12):
            status = runtime.step()
            states.append(status.state)
            self.assertTrue(runtime.world.in_bounds(status.pose.x, status.pose.y))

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
        for _ in range(12):
            status = runtime.step()
            states.append(status.state)
            self.assertTrue(runtime.world.in_bounds(status.pose.x, status.pose.y))
            self.assertNotIn(status.pose.cell, runtime.world.obstacles)

        self.assertIn(RobotState.OBSTACLE_AVOIDANCE, states)


if __name__ == "__main__":
    unittest.main()
