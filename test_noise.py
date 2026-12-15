import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / "before.jsonl"
AFTER = ROOT / "after.jsonl"


def run(before=BEFORE, after=AFTER, hours="1", fmt="--json"):
    return subprocess.run([sys.executable, str(ROOT / "noise.py"), "--before", str(before),
                           "--after", str(after), "--before-hours", "2", "--after-hours", hours, fmt],
                          capture_output=True, text=True, timeout=5)


class CliTests(unittest.TestCase):
    def test_rank_and_time_normalize(self):
        r = run()
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["before_count"], 5)
        self.assertEqual(data["after_count"], 3)
        self.assertEqual(data["change_per_hour"], .5)
        self.assertEqual(data["rules"][0]["rule"], "slow-request")
        states = {row["rule"]: row["state"] for row in data["rules"]}
        self.assertEqual(states["queue-backlog"], "new_in_after")
        self.assertEqual(states["stale-cache"], "absent_in_after")

    def test_empty_exports_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "empty"
            p.write_text("")
            self.assertEqual(json.loads(run(p, p).stdout)["rules"], [])

    def test_invalid_input_and_duration(self):
        self.assertEqual(run(hours="nan").returncode, 2)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad"
            p.write_text('{"service":"missing-rule"}')
            r = run(after=p)
            self.assertEqual(r.returncode, 2)
            self.assertIn("after: line 1", r.stderr)

    def test_text_threshold_does_not_make_change_an_error(self):
        r = run(fmt="--limit=1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Showing 1 of 3 rules", r.stdout)
