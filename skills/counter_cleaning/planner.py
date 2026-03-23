from __future__ import annotations

from app.types import Heading
from planning.coverage_planner import CoveragePlanner


class CounterCleaningPlanner:
    """Adapter around the generic coverage planner for countertop behavior."""

    def __init__(self, width: int, height: int) -> None:
        self._coverage_planner = CoveragePlanner(width, height)

    def generate_path(self) -> list[tuple[int, int]]:
        return self._coverage_planner.generate_path()

    def sweep_heading_for_row(self, row: int) -> Heading:
        return self._coverage_planner.sweep_heading_for_row(row)

    def has_next_row(self, row: int) -> bool:
        return self._coverage_planner.has_next_row(row)
