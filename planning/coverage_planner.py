from __future__ import annotations

from app.types import Heading


class CoveragePlanner:
    """Generate simple row-by-row coverage plans for rectangular workspaces."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height

    def generate_path(self) -> list[tuple[int, int]]:
        path: list[tuple[int, int]] = []
        for row in range(self.height):
            xs = range(self.width) if row % 2 == 0 else range(self.width - 1, -1, -1)
            for x in xs:
                path.append((x, row))
        return path

    def sweep_heading_for_row(self, row: int) -> Heading:
        return Heading.EAST if row % 2 == 0 else Heading.WEST

    def has_next_row(self, row: int) -> bool:
        return row < self.height - 1

    def next_row_index(self, row: int) -> int | None:
        if not self.has_next_row(row):
            return None
        return row + 1
