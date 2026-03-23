from __future__ import annotations

import pygame

from config import load_config
from sim.renderer import SimulationRenderer
from sim.robot_runtime import SimulationRuntime


def main() -> None:
    config = load_config()
    pygame.init()

    runtime = SimulationRuntime(config)
    renderer = SimulationRenderer(config)
    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        status = runtime.step()
        renderer.render(runtime.world, status)
        clock.tick(config.fps)

    pygame.quit()


if __name__ == "__main__":
    main()
