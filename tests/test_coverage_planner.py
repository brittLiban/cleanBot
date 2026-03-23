from __future__ import annotations

import unittest

from planning.coverage_planner import CoveragePlanner


class CoveragePlannerTests(unittest.TestCase):
    def test_generate_lawnmower_path(self) -> None:
        planner = CoveragePlanner(width=4, height=3)
        self.assertEqual(
            planner.generate_path(),
            [
                (0, 0),
                (1, 0),
                (2, 0),
                (3, 0),
                (3, 1),
                (2, 1),
                (1, 1),
                (0, 1),
                (0, 2),
                (1, 2),
                (2, 2),
                (3, 2),
            ],
        )


if __name__ == "__main__":
    unittest.main()
