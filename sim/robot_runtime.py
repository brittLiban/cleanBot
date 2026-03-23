from __future__ import annotations

from config import SimulationConfig
from core.controller import RobotController
from core.faults import FaultManager
from core.localization import LocalizationEngine
from core.runtime import RobotRuntime
from core.safety import SafetySupervisor
from core.state_machine import RobotStateMachine
from sim.mock_motors import MockDriveBase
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
        drive_base = MockDriveBase(self.world)
        pump = MockPumpController(self.world)
        controller = RobotController(drive_base, pump)
        skill = CounterCleaningSkill(config.grid_width, config.grid_height)

        self.runtime = RobotRuntime(
            sensor_system=sensors,
            controller=controller,
            safety_manager=SafetySupervisor(),
            fault_manager=FaultManager(),
            localization_engine=LocalizationEngine(config.start_pose),
            state_machine=RobotStateMachine(),
            skill=skill,
            initial_pose=config.start_pose,
            coverage_provider=lambda: self.world.coverage_stats().coverage_percent,
            telemetry=NullLogger(),
        )

    def step(self):
        return self.runtime.step()
