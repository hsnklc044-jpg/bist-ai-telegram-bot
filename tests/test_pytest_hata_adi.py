"""A failed test's name must be printed even when the run is quiet (-q) and only the last lines are kept (23.12.2026:
a full run showed '1 failed' and the name was lost; four later runs were clean, so the test is still unknown)."""

import tomllib
import unittest
from pathlib import Path


class PytestReportsFailedNamesTest(unittest.TestCase):
    def test_short_summary_lists_failures_and_errors(self):
        config = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
        addopts = config["tool"]["pytest"]["ini_options"].get("addopts", "")
        self.assertIn("-rfE", addopts.split())
