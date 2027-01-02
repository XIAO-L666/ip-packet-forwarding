import unittest
from pathlib import Path

from c09_report import report


class ReportTest(unittest.TestCase):
    def test_checked_in_results_match_simulation(self):
        path = Path(__file__).resolve().parents[1] / "docs" / "C09-仿真记录.md"
        self.assertEqual(report(), path.read_text(encoding="utf-8"))
