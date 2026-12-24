"""Offline acceptance checks for the text adapter and the recorded Desktop runs."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from evidence_inventory import verified_paths
from ai_cali import solve
from ai_cali.live import cooperate

ROOT = Path(__file__).resolve().parents[1]
PLAN = dict(kind="plan", capacity=4, jobs=[
    dict(id="a", cost=4, benefit=6, requires=[]),
    dict(id="b", cost=2, benefit=2, requires=[]),
    dict(id="c", cost=2, benefit=5, requires=["b"]),
])
CITE = dict(kind="citation", quote="exact", sources={"doc": "start\nexact"})
PAIRED = dict(kind="paired", both_success=8, old_only_success=2, new_only_success=5,
              neither_success=1, saving_per_avoided=9, loss_per_introduced=15, total_cost=4)


class LiveTests(unittest.TestCase):
    def test_correct_draft_kept_verbatim_without_investigation(self):
        raw = '{ "introduced":2, "avoided":5, "net":11 }'
        generate = Mock(return_value=raw)
        with patch("ai_cali.paired.reconstruct") as rebuild:
            result = cooperate(PAIRED, "demo", generate)
        generate.assert_called_once()
        rebuild.assert_not_called()
        self.assertEqual(result["status"], "kept")
        self.assertEqual(result["answer"], result["original"])
        self.assertEqual(result["turns"][0]["response"], raw)

    def test_inferior_plan_gets_task_only_search_and_checked_revision(self):
        generate = Mock(side_effect=['["a"]', '["b","c"]'])
        with patch("ai_cali.plan.reconstruct", return_value=["b", "c"]) as rebuild:
            result = cooperate(PLAN, "demo", generate)
        rebuild.assert_called_once_with(PLAN)
        self.assertIsNot(rebuild.call_args.args[0], PLAN)
        initial, revision = [c.args[0] for c in generate.call_args_list]
        self.assertNotIn("findings", initial)
        self.assertIn(json.dumps(PLAN), initial)
        self.assertIn(result["findings"][0], revision)
        self.assertIn(json.dumps(result["reconstruction"]), revision)
        self.assertEqual(result["status"], "corrected")
        self.assertEqual(result["before"]["benefit"], 6)
        self.assertEqual(result["reconstruction_evidence"]["benefit"], 7)
        self.assertEqual(result["after"]["subsets_checked"], 8)
        self.assertEqual(result["answer"], ["b", "c"])

    def test_failed_revision_never_falls_back_to_reconstruction(self):
        for final in ['["a"]', '["c"]', '[] trailing', RuntimeError("sensitive")]:
            generate = Mock(side_effect=['["a"]', final])
            result = cooperate(PLAN, "demo", generate)
            self.assertEqual(generate.call_count, 2)
            self.assertFalse(result["verified"])
            self.assertIsNone(result["answer"])
            self.assertNotIn("sensitive", str(result))

    def test_unverified_analysis_is_neither_sent_nor_released(self):
        for candidate in [None, {"source": "doc", "line": 1}]:
            generate = Mock(return_value='{"source":"absent","line":2}')
            with patch("ai_cali.citation.reconstruct", return_value=candidate):
                result = cooperate(CITE, "demo", generate)
            generate.assert_called_once()
            self.assertEqual(result["status"], "blocked")
            self.assertIsNone(result["answer"])

    def test_citation_location_rechecked_and_nonunique_repair_blocked(self):
        for text, status in [("start\nexact", "corrected"), ("start", "blocked"),
                             ("start\nexact\nexact", "blocked")]:
            generate = Mock(side_effect=['{"source":"doc","line":1}',
                                         '{"source":"doc","line":2}'])
            result = cooperate(dict(CITE, sources={"doc": text}), "demo", generate)
            self.assertEqual(result["status"], status)
            self.assertEqual(generate.call_count, 2 if status == "corrected" else 1)

    def test_null_draft_feedback_does_not_assert_absence(self):
        generate = Mock(side_effect=['null', '{"source":"doc","line":2}'])
        result = cooperate(CITE, 'demo', generate)
        feedback = json.loads(result['turns'][1]['prompt'].split(' Reconsider your answer using this checked analysis: ', 1)[1])
        self.assertIsNone(feedback['original'])
        self.assertEqual(feedback['findings'], ['No citation location supplied; existence and uniqueness are not established by this answer.'])
        self.assertEqual(feedback['reconstruction'], {'source': 'doc', 'line': 2})
        self.assertTrue(feedback['reconstruction_evidence']['exact_match'])
        self.assertEqual(result['status'], 'corrected')

    def test_ambiguous_faulty_reconstruction_never_reaches_model(self):
        task = dict(CITE, sources={"doc": "exact\nexact"})
        generate = Mock(return_value='null')
        with patch("ai_cali.citation.reconstruct", return_value={"source": "doc", "line": 1}):
            result = cooperate(task, "demo", generate)
        generate.assert_called_once()
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["verified"])
        self.assertIsNone(result["answer"])
        self.assertEqual(result["after"]["matching_lines"], 2)

    def test_invalid_input_never_leaves_host(self):
        generate = Mock()
        for task, model in [(dict(PLAN, extra=0), "demo"), (CITE, " "), ({}, "demo")]:
            self.assertIsNone(cooperate(task, model, generate)["answer"])
        generate.assert_not_called()

    def test_revision_cannot_rewrite_constraints_or_trace(self):
        def revise(task, feedback):
            task["capacity"] = 8
            feedback["reconstruction"].clear()
            return ["a", "b", "c"]
        record = solve(PLAN, lambda _: ["a"], revise=revise)
        self.assertEqual(record["reconstruction"], ["b", "c"])
        self.assertEqual(record["after"]["cost"], 8)
        self.assertIsNone(record["answer"])

    def test_transport_failure_cannot_create_a_synthetic_answer(self):
        result = cooperate(PAIRED, "demo", Mock(side_effect=TimeoutError("private")))
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("private", str(result))
        self.assertNotIn("original", result)
        self.assertIsNone(result["answer"])

    def test_malformed_model_text_is_not_an_improvement(self):
        for raw in ['{"line":1,"line":2}', 'NaN', '1e1000', 'prose', '']:
            generate = Mock(return_value=raw)
            result = cooperate(CITE, "demo", generate)
            generate.assert_called_once()
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["turns"][0]["response"], raw)

    def test_stdio_adapter(self):
        for response, code in [('["b","c"]', 0), ('["a"]\n["a"]', 2)]:
            p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools/live.py"),
                                "-", "demo"], input=json.dumps(PLAN) + "\n" + response + "\n",
                               text=True, capture_output=True)
            self.assertEqual(p.returncode, code, p.stderr)
            record = json.loads(p.stdout)
            self.assertEqual(record["verified"], code == 0)
            self.assertEqual(p.stderr.splitlines(), [t["prompt"] for t in record["turns"]])

    def test_recorded_desktop_evidence_replays(self):
        kinds, statuses = set(), set()
        for path in verified_paths("acr01"):
            record = json.loads(path.read_text(encoding="utf-8"))
            kinds.add(record["task"]["kind"])
            statuses.add(record["status"])
            self.assertGreater(record["elapsed_s"], 0)
            self.assertGreaterEqual(record["cpu_s"], 0)
            if path.name == "handoff.json":
                source = json.loads(path.with_name("monitor.json").read_text(encoding="utf-8"))
                self.assertEqual(source["status"], "blocked")
                self.assertIn("revision_error", source["desktop"])
                self.assertNotIn("response", source["turns"][1])
                self.assertEqual(record["task"], source["task"])
                self.assertEqual(record["turns"][0]["response"], source["turns"][0]["response"])
                self.assertEqual(record["turns"][1]["prompt"], source["turns"][1]["prompt"])
                self.assertIn(source["model"], record["model"])
                self.assertIn(record["handoff"]["revision"].split(" (")[0], record["model"])
                self.assertFalse(record["handoff"]["live_desktop_revision"])
                self.assertEqual(record["status"], "corrected")
                self.assertEqual(record["answer"], {"source": "monitor", "line": 1138})
            else:
                self.assertTrue(record["model"].endswith("-free"))
                self.assertTrue(record["desktop"]["context"])
                self.assertTrue(record["desktop"]["cache_hit"])
            self.assertGreaterEqual(record["elapsed_s"], sum(t["elapsed_s"] for t in record["turns"]))
            responses = iter(record["turns"])

            def replay_turn(prompt):
                turn = next(responses)
                if "response" not in turn:
                    raise EOFError
                return turn["response"]

            replay = cooperate(record["task"], record["model"], replay_turn)
            for key, value in replay.items():
                if key not in {"elapsed_s", "cpu_s", "turns"}:
                    expected = record[key]
                    if key in {'findings', 'remaining'} and expected == ['No unique matching line. Obtain more evidence.']:
                        expected = ['No citation location supplied; existence and uniqueness are not established by this answer.']
                    self.assertEqual(expected, value, path.name)
            self.assertEqual(len(record["turns"]), len(replay["turns"]))
            for actual, expected in zip(record["turns"], replay["turns"]):
                self.assertEqual(actual["prompt"].replace('No unique matching line. Obtain more evidence.', 'No citation location supplied; existence and uniqueness are not established by this answer.'), expected["prompt"])
                self.assertGreater(actual["elapsed_s"], 0)
            if record["status"] == "corrected":
                self.assertEqual(len(record["turns"]), 2)
                self.assertTrue(record["findings"])
                self.assertEqual(record["answer"], record["reconstruction"])
                self.assertNotEqual(record["original"], record["answer"])
            elif record["status"] == "kept":
                self.assertEqual(len(record["turns"]), 1)
                self.assertEqual(record["original"], record["answer"])
            else:
                self.assertFalse(record["verified"])
                self.assertIsNone(record["answer"])
        self.assertEqual(kinds, {"paired", "citation", "plan"})
        self.assertTrue({"kept", "corrected", "blocked"} <= statuses)
