import re
import subprocess
import unittest
from pathlib import Path

from scoring import DEFAULT_WEIGHTS, Result, same_band, summarize


class DecisionCardTests(unittest.TestCase):
    def test_read_only_workflow_matches_the_calculator(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/scoring.md").read_text(encoding="utf-8")
        weights = tuple(map(int, re.findall(r"^\| [^|]+ \| (\d+)% \|", guide, re.MULTILINE)))
        self.assertEqual(weights, DEFAULT_WEIGHTS)
        self.assertEqual(summarize([8] * 6, [25, 25, 20, 15, 10, 5]).coverage, 1)
        self.assertFalse(summarize([8, 8, 8, None, None, None], [25, 25, 20, 15, 10, 5]).insufficient)

    def test_missing_information_is_not_zero(self):
        self.assertEqual(summarize([None] * 6), Result(None, 0, 0, 10))
        self.assertEqual(summarize([0] * 6), Result(0, 1, 0, 0))
        single = summarize([8, None, None, None, None, None])
        self.assertEqual(single, Result(8, .25, 2, 9.5))
        self.assertEqual(single.band, "信息不足，先补关键信息")
        self.assertEqual(summarize([9, 8, None, None, 7, 7]).band, "值得聊")
        partial = summarize([4, 6, 5, None, None, None])
        self.assertEqual(partial, Result(5, .65, 3.25, 6.75))
        self.assertTrue(partial.insufficient)
        self.assertTrue(summarize([9, 9, 9, None, None, None]).insufficient)

    def test_custom_weights_and_ties(self):
        self.assertEqual(summarize([10, 0, None, None, None, None], [3, 1, 0, 0, 0, 0]).score, 7.5)
        with self.assertRaisesRegex(ValueError, "方向"):
            summarize([5] * 6, [1, 2, 1, 1, 1, 1])
        self.assertTrue(same_band(8.1499, 8))
        self.assertFalse(same_band(8.15, 8))
        for value in [True, -1, 11, float("nan")]:
            with self.assertRaises(ValueError):
                summarize([value] * 6)

    def test_private_records_never_enter_the_index(self):
        root = Path(__file__).resolve().parents[1]
        tracked = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "profile/profile.yaml", "reports"], cwd=root
        ).decode().split("\0")
        self.assertFalse(set(tracked) - {"", "reports/.gitkeep"}, "请从版本库撤出真实档案与个人报告")
        for path in ["profile/profile.yaml", "reports/sample.md"]:
            subprocess.run(["git", "check-ignore", "-q", path], cwd=root, check=True)
