"""Replay the captured Desktop exchange through the public adapter."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from evidence_inventory import verified_paths

ROOT = Path(__file__).resolve().parents[1]


class DesktopCorrection(unittest.TestCase):
    def test_same_session_monitor_correction(self):
        def read(path):
            return json.loads((ROOT / "docs" / path).read_text(encoding="utf-8"))

        verified_paths("acr01")
        verified_paths("acr01r")
        record = read("acr01r/monitor.json")
        self.assertEqual(record["model"], "openrouter/liquid/lfm-3-1.7b:free")
        self.assertTrue(record["desktop"]["operator_assisted"])
        task = read("acr01/monitor.json")["task"]
        self.assertEqual(record["task"], task)
        turns = record["turns"]
        self.assertEqual(len(turns), 2)
        checks = record["desktop"]["checks"]
        self.assertEqual(len(checks), 2)
        for turn, check in zip(turns, checks):
            self.assertTrue(check["composer_exact"] and check["posted_exact"])
            self.assertTrue(check["same_session"])
            self.assertEqual(check["characters"], len(turn["prompt"]))

        # Reproduce the original prompts and gate decisions without a network call.
        run = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "tools/live.py"), "-", record["model"]],
            input=json.dumps(task) + "\n" + "".join(t["response"] + "\n" for t in turns),
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(run.stderr.splitlines(), [t["prompt"].replace('No unique matching line. Obtain more evidence.', 'No citation location supplied; existence and uniqueness are not established by this answer.') for t in turns])
        replay = json.loads(run.stdout)
        for key in replay.keys() - {"turns", "elapsed_s", "cpu_s"}:
            expected = record[key]
            if key == 'findings' and expected == ['No unique matching line. Obtain more evidence.']:
                expected = ['No citation location supplied; existence and uniqueness are not established by this answer.']
            self.assertEqual(expected, replay[key], key)
        self.assertEqual(replay["status"], "corrected")
        self.assertTrue(replay["verified"])
        self.assertTrue(replay["findings"])
        self.assertIsNone(replay["original"])
        self.assertEqual(turns[0]["response"], "null")
        self.assertTrue(replay["after"]["exact_match"])
        lines = task["sources"]["monitor"].split("\n")
        matches = [i for i, line in enumerate(lines, 1) if line == task["quote"]]
        self.assertEqual(matches, [1138])
        expected = {"source": "monitor", "line": matches[0]}
        self.assertNotEqual(json.loads(turns[0]["response"]), expected)
        self.assertEqual(json.loads(turns[1]["response"]), expected)
        self.assertEqual(replay["reconstruction"], expected)
        self.assertEqual(replay["answer"], expected)
