from __future__ import annotations

from dataclasses import dataclass

from app.types import Heading, RobotPose


@dataclass(frozen=True)
class SimulationConfig:
    grid_width: int = 20
    grid_height: int = 12
    cell_size: int = 36
    fps: int = 8
    hud_height: int = 120
    background_color: tuple[int, int, int] = (248, 244, 232)
    grid_color: tuple[int, int, int] = (214, 208, 196)
    obstacle_color: tuple[int, int, int] = (210, 74, 74)
    cleaned_color: tuple[int, int, int] = (103, 190, 182)
    robot_color: tuple[int, int, int] = (255, 163, 26)
    text_color: tuple[int, int, int] = (34, 34, 34)
    arrow_color: tuple[int, int, int] = (35, 35, 35)
    start_pose: RobotPose = RobotPose(0, 0, Heading.EAST)
    obstacles: tuple[tuple[int, int], ...] = (
        (5, 2),
        (6, 2),
        (11, 4),
        (4, 7),
        (13, 8),
        (14, 8),
    )


def load_config() -> SimulationConfig:
    return SimulationConfig()
