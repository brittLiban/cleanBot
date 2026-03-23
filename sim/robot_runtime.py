from __future__ import annotations

from config import SimulationConfig
from core.controller import RobotController
from core.runtime import RobotRuntime
from core.safety import SafetyManager
from core.state_machine import RobotStateMachine
from sim.mock_motors import MockMotorController
from sim.mock_pump import MockPumpController
from sim.mock_sensors import MockSensorSystem
from sim.world import SimWorld
from skills.counter_cleaning import CounterCleaningSkill
from telemetry.logger import NullLogger


class SimulationRuntime:
    """Compose the reusable core runtime with simulation backends."""

    def __init__(self, config: SimulationConfig) -> None:
        self.world = SimWorld(
            width=config.grid_width,
            height=config.grid_height,
            obstacles=set(config.obstacles),
            robot_pose=config.start_pose,
        )

        sensors = MockSensorSystem(self.world)
        motors = MockMotorController(self.world)
        pump = MockPumpController(self.world)
        controller = RobotController(motors, pump)
        skill = CounterCleaningSkill(config.grid_width, config.grid_height)

        self.runtime = RobotRuntime(
            sensor_system=sensors,
            controller=controller,
            safety_manager=SafetyManager(),
            state_machine=RobotStateMachine(),
            skill=skill,
            coverage_provider=lambda: self.world.coverage_stats().coverage_percent,
            telemetry=NullLogger(),
        )

    def step(self):
        return self.runtime.step()
