from __future__ import annotations

import sys

try:
    import pygame
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Pygame is not installed. Use Python 3.12, run .\\scripts\\setup.ps1, then start the simulator again."
    ) from exc

from config import load_config
from sim.renderer import SimulationRenderer
from sim.robot_runtime import SimulationRuntime


def main() -> None:
    if sys.version_info >= (3, 14):
        raise SystemExit(
            "Python 3.14 is not supported for this simulator yet because Pygame does not provide a compatible Windows wheel. "
            "Install Python 3.12 and run .\\scripts\\setup.ps1."
        )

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
