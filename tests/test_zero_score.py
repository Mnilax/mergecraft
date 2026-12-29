import subprocess
import sys
import unittest
from pathlib import Path

from examples import zero_score


class ZeroScoreTests(unittest.TestCase):
    def test_counterexamples(self):
        other = {"score": 123}
        self.assertEqual(zero_score.original({"score": 0}, other), 123)
        self.assertEqual(zero_score.first_try({"score": 0}, other), 0)
        self.assertIsNone(zero_score.first_try({"score": None}, other))

    def test_repair(self):
        for story, expected in [({}, 123), ({"score": None}, 123),
                                ({"score": 0}, 0), ({"score": 7}, 7)]:
            with self.subTest(story=story):
                self.assertEqual(zero_score.repaired(story, {"score": 123}), expected)

    def test_demo_runs_without_input(self):
        demo = Path(zero_score.__file__)
        subprocess.run([sys.executable, demo], stdin=subprocess.DEVNULL,
                       capture_output=True, check=True, timeout=10)
