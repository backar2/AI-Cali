"""Acceptance cases for observable correction, with no external model or project writes."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from ai_cali import solve, review, regulate

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


class RegulationTests(unittest.TestCase):
    def test_generic_host_checks_completeness_then_recovers_omitted_items(self):
        events = []
        def verify(task, answer):
            events.append("check")
            missing = sorted(set(task) - set(answer))
            return (["missing evidence"] if missing else []), {"missing": missing}
        def independent(task):
            events.append("investigate")
            self.assertEqual(task, ["source", "destination"])
            return sorted(task)
        result = regulate(["source", "destination"], lambda _: ["source"],
                          inspect=verify, investigate=independent)
        self.assertEqual(events, ["check", "investigate", "check"])
        self.assertEqual(result["after"], {"missing": []})
        self.assertEqual(result["status"], "corrected")

    def test_empty_or_malformed_approval_cannot_release_an_answer(self):
        for record in [([], {}), (None, {"ok": True}), None]:
            result = regulate({}, lambda _: "draft", inspect=lambda *_: record,
                              investigate=lambda _: "replacement")
            self.assertEqual(result["status"], "blocked")
            self.assertIsNone(result["answer"])

    def test_draft_provider_exception_is_blocked_without_leaking_details(self):
        def unavailable(_):
            raise RuntimeError("private detail")
        result = solve(fixture("plan")["task"], unavailable)
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("private detail", str(result))

    def test_f21_reversed_meaning_even_when_decision_sign_is_unchanged(self):
        request = fixture("paired")
        result = review(request)
        self.assertEqual(result["status"], "corrected")
        self.assertEqual(result["original"]["net"], -470)
        self.assertEqual(result["answer"], {"avoided": 45, "introduced": 35, "net": -170})
        self.assertTrue(result["findings"])
        self.assertTrue(result["verified"])

    def test_valid_answer_needs_no_intervention(self):
        request = fixture("paired")
        request["proposal"] = {"avoided": 45, "introduced": 35, "net": -170}
        with patch("ai_cali.paired.reconstruct") as investigate:
            result = review(request)
            investigate.assert_not_called()
        self.assertEqual(result["status"], "kept")
        self.assertEqual(result["original"], result["answer"])

    def test_same_total_does_not_excuse_bad_transitions(self):
        request = fixture("paired")
        request["proposal"] = {"avoided": 48, "introduced": 37, "net": -170}
        self.assertEqual(review(request)["answer"]["introduced"], 35)

    def test_reconstruct_from_new_inputs(self):
        request = fixture("paired")
        request["task"].update(old_only_success=2, new_only_success=7, total_cost=5)
        self.assertEqual(review(request)["answer"], {"avoided": 7, "introduced": 2, "net": 43})

    def test_feasible_but_inferior_plan(self):
        request = fixture("plan")
        result = review(request)
        self.assertEqual(result["answer"], ["build", "prepare"])
        self.assertEqual(result["before"]["benefit"], 9)
        self.assertEqual(result["after"]["benefit"], 13)
        self.assertIn("better", " ".join(result["findings"]).lower())

    def test_constraints_and_unknown_proposal_ids(self):
        for proposal in [["build"], ["build", "quick"], ["build", "build"], ["other"], None]:
            with self.subTest(proposal=proposal):
                result = review(dict(fixture("plan"), proposal=proposal))
                self.assertEqual(result["status"], "corrected")
                self.assertEqual(result["answer"], ["build", "prepare"])

    def test_cycles_and_empty_selection(self):
        request = fixture("plan")
        request["task"]["jobs"][1]["requires"] = ["build"]
        self.assertEqual(review(request)["answer"], ["build", "prepare"])
        request["task"]["capacity"] = 0
        self.assertEqual(review(request)["answer"], [])

    def test_ties_minimize_cost_then_ids(self):
        request = fixture("plan")
        request["task"]["capacity"] = 2
        request["task"]["jobs"] = [
            dict(id=name, cost=cost, benefit=8, requires=[])
            for name, cost in [("a", 2), ("c", 1), ("b", 1)]
        ]
        request["task"]["jobs"][1]["benefit"] = -1
        self.assertEqual(review(request)["answer"], ["b"])
        request["task"]["capacity"] = 1
        request["task"]["jobs"][1]["benefit"] = 8
        self.assertEqual(review(request)["answer"], ["b"])

    def test_bad_evidence_is_never_repaired_by_guessing(self):
        for field, value in [("old_only_success", -4), ("total_cost", True), ("extra_rule", 1)]:
            req = fixture("paired")
            req["task"][field] = value
            self.assertEqual(review(req)["status"], "blocked")

    def test_unsupported_requirements_and_excess_size(self):
        request = fixture("plan")
        request["task"]["jobs"][1]["requires"] = ["missing"]
        self.assertEqual(review(request)["status"], "blocked")
        request["task"]["jobs"] = [dict(id=str(i), cost=1, benefit=2, requires=[]) for i in range(17)]
        self.assertEqual(review(request)["status"], "blocked")

    def test_proposer_cannot_rewrite_the_mission(self):
        task = fixture("plan")["task"]
        saved = deepcopy(task)
        def model(prompt):
            prompt["capacity"] = 999
            return ["quick", "build", "prepare"]
        result = solve(task, model)
        self.assertEqual(task, saved)
        self.assertEqual(result["answer"], ["build", "prepare"])

    def test_wrong_repair_withholds_answer_after_one_attempt(self):
        with patch("ai_cali.plan.reconstruct", return_value=["build"]) as repair:
            result = review(fixture("plan"))
            self.assertEqual(repair.call_count, 1)
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["verified"])
        self.assertIsNone(result["answer"])

    def test_unavailable_investigation_is_not_success(self):
        with patch("ai_cali.paired.reconstruct", side_effect=RuntimeError("unavailable")):
            result = review(fixture("paired"))
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["answer"])

    def test_cli_rejects_duplicate_fields(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools/cali.py"), "-"],
                                input='{"task": {}, "task": {}, "proposal": []}', capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "blocked")

    def test_find_stale_citation_in_verified_project_copy(self):
        source = (ROOT / "tests/fixtures/acceptance.txt").read_text(encoding="utf-8")
        quote = "    bound.require_executions(evidence)"
        task = {"kind": "citation", "quote": quote, "sources": {"acceptance.py": source}}
        result = solve(task, lambda _: {"source": "acceptance.py", "line": 1})
        self.assertEqual(result["status"], "corrected")
        self.assertEqual(result["answer"], {"source": "acceptance.py", "line": 79})

    def test_ambiguous_or_absent_quote_never_becomes_a_citation(self):
        for text in ["same\nsame", "unrelated"]:
            req = {"kind": "citation", "quote": "same", "sources": {"A": text}}
            result = solve(req, lambda _: {"source": "missing", "line": 8})
            self.assertEqual(result["status"], "blocked")
            self.assertIsNone(result["answer"])

    def test_supported_citation_stays_unchanged(self):
        req = {"kind": "citation", "quote": "same", "sources": {"A": "same\nsame"}}
        result = solve(req, lambda _: {"source": "A", "line": 2})
        self.assertEqual(result["status"], "kept")

    def test_no_model_call_when_mission_unverifiable(self):
        called = []
        result = solve({"kind": "unregistered"}, lambda task: called.append(task))
        self.assertFalse(called)
        self.assertEqual(result["status"], "blocked")
