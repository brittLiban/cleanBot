from __future__ import annotations

import pygame

from app.types import Heading, RuntimeStatus
from config import SimulationConfig
from sim.world import SimWorld


class SimulationRenderer:
    """Pygame-only renderer for the simulation world."""

    def __init__(self, config: SimulationConfig) -> None:
        self._config = config
        self._grid_width_px = config.grid_width * config.cell_size
        self._grid_height_px = config.grid_height * config.cell_size
        self._screen = pygame.display.set_mode(
            (self._grid_width_px, self._grid_height_px + config.hud_height)
        )
        pygame.display.set_caption("KitchenBot Counter Cleaning Simulator")
        self._font = pygame.font.SysFont("consolas", 20)
        self._small_font = pygame.font.SysFont("consolas", 16)

    def render(self, world: SimWorld, status: RuntimeStatus) -> None:
        self._screen.fill(self._config.background_color)
        self._draw_cells(world)
        self._draw_grid()
        self._draw_robot(world)
        self._draw_hud(status)
        pygame.display.flip()

    def _draw_cells(self, world: SimWorld) -> None:
        for x in range(world.width):
            for y in range(world.height):
                rect = pygame.Rect(
                    x * self._config.cell_size,
                    y * self._config.cell_size,
                    self._config.cell_size,
                    self._config.cell_size,
                )

                if (x, y) in world.cleaned_cells:
                    pygame.draw.rect(self._screen, self._config.cleaned_color, rect)

                if (x, y) in world.obstacles:
                    pygame.draw.rect(self._screen, self._config.obstacle_color, rect)

    def _draw_grid(self) -> None:
        for x in range(self._config.grid_width + 1):
            px = x * self._config.cell_size
            pygame.draw.line(
                self._screen,
                self._config.grid_color,
                (px, 0),
                (px, self._grid_height_px),
                1,
            )

        for y in range(self._config.grid_height + 1):
            py = y * self._config.cell_size
            pygame.draw.line(
                self._screen,
                self._config.grid_color,
                (0, py),
                (self._grid_width_px, py),
                1,
            )

    def _draw_robot(self, world: SimWorld) -> None:
        padding = max(4, self._config.cell_size // 6)
        rect = pygame.Rect(
            (world.robot_pose.x * self._config.cell_size) + padding,
            (world.robot_pose.y * self._config.cell_size) + padding,
            self._config.cell_size - (padding * 2),
            self._config.cell_size - (padding * 2),
        )
        pygame.draw.rect(self._screen, self._config.robot_color, rect, border_radius=6)

        center_x = (world.robot_pose.x * self._config.cell_size) + (self._config.cell_size // 2)
        center_y = (world.robot_pose.y * self._config.cell_size) + (self._config.cell_size // 2)
        offset = self._config.cell_size // 3

        arrow_tip = {
            Heading.NORTH: (center_x, center_y - offset),
            Heading.EAST: (center_x + offset, center_y),
            Heading.SOUTH: (center_x, center_y + offset),
            Heading.WEST: (center_x - offset, center_y),
        }[world.robot_pose.heading]
        pygame.draw.line(self._screen, self._config.arrow_color, (center_x, center_y), arrow_tip, 4)
        pygame.draw.circle(self._screen, self._config.arrow_color, arrow_tip, 4)

    def _draw_hud(self, status: RuntimeStatus) -> None:
        hud_rect = pygame.Rect(0, self._grid_height_px, self._grid_width_px, self._config.hud_height)
        pygame.draw.rect(self._screen, (255, 251, 242), hud_rect)
        pygame.draw.line(
            self._screen,
            self._config.grid_color,
            (0, self._grid_height_px),
            (self._grid_width_px, self._grid_height_px),
            2,
        )

        lines = [
            f"State: {status.state.name}",
            f"Command: {status.current_command}",
            f"Coverage: {status.coverage_percent:.1f}%",
            f"Pose: ({status.pose.x}, {status.pose.y}) {status.pose.heading.name}",
            f"Pump: {'ON' if status.pump_enabled else 'OFF'}",
            f"Motion: {status.motion_progress.summary}",
            f"Safety: {status.safety_status.name}",
            f"Fault: {status.active_fault.code.name if status.active_fault else 'NONE'}",
        ]

        for index, text in enumerate(lines):
            font = self._font if index < 3 else self._small_font
            surface = font.render(text, True, self._config.text_color)
            self._screen.blit(surface, (12, self._grid_height_px + 8 + (index * 16)))
