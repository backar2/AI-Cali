"""One automatic correction attempt. Only verified answers are eligible for use."""
from copy import deepcopy

from . import citation, paired, plan

METHODS = {"citation": citation, "paired": paired, "plan": plan}


def blocked(reason):
    return {"status": "blocked", "verified": False, "answer": None, "reason": reason}


def solve(task, propose, *, revise=None):
    """Request a task-only proposal. Optionally request one evidence-guided revision."""
    if type(task) is not dict or type(task.get("kind")) is not str:
        return blocked("Expected a task with a supported kind.")
    method = METHODS.get(task["kind"])
    if method is None:
        return blocked("Unsupported task. No independent check is available.")
    mission = deepcopy(task)
    try:
        method.validate(mission)
    except ValueError as exc:
        return blocked(str(exc))

    return regulate(mission, propose, inspect=method.inspect, investigate=method.reconstruct,
                    inspect_repair=getattr(method, "inspect_repair", None),
                    check_label=method.CHECK, investigation_label=method.INVESTIGATE,
                    revise=revise)


def regulate(task, propose, *, inspect, investigate, inspect_repair=None, revise=None,
             check_label="Check the draft against the task.",
             investigation_label="Reconstruct independently from the task."):
    """Trusted host API. inspect returns (list of violations, dict of evidence).

    An empty violation list is approval only when accompanied by evidence.
    Investigators receive no draft or findings. Use JSON-like values and pure checks.
    An optional inspect_repair must perform all ordinary checks plus repair-specific checks.
    If supplied, revise(task, feedback) must return a fresh answer for verification.
    """
    def examine(answer, *, repair=False):
        checker = inspect_repair if repair and inspect_repair is not None else inspect
        issues, facts = checker(deepcopy(mission), deepcopy(answer))
        if type(issues) is not list or type(facts) is not dict:
            raise TypeError("Invalid assessment")
        if not issues and (not facts or answer is None):
            raise ValueError("Missing evidence or answer")
        return deepcopy(issues), deepcopy(facts)

    result = blocked("No verified answer.")
    result["steps"] = []
    stage = "proposal"
    try:
        mission = deepcopy(task)
        original = deepcopy(propose(deepcopy(mission)))
        result["original"] = original
        stage = "initial check"
        findings, before = examine(original)
        result.update(findings=findings, before=before)
        result["steps"].append(check_label)
        if findings:
            stage = "independent reconstruction"
            # Deliberately withhold the draft and its diagnosis from the investigator.
            result["steps"].append(investigation_label)
            candidate = deepcopy(investigate(deepcopy(mission)))
            stage = "verification"
            result["steps"].append("Recheck replacement against the unchanged mission.")
            remaining, after = examine(candidate, repair=True)
            if not remaining and revise is not None:
                stage = "revision"
                result.update(reconstruction=candidate, reconstruction_evidence=after)
                result["steps"].append("Send checked findings for one model revision.")
                feedback = dict(original=original, findings=findings, before=before,
                                reconstruction=candidate, reconstruction_evidence=after)
                candidate = deepcopy(revise(deepcopy(mission), deepcopy(feedback)))
                stage = "revision verification"
                result["steps"].append("Check the model revision against the original task.")
                remaining, after = examine(candidate, repair=True)
            result.update(after=after, remaining=remaining)
            if remaining:
                result["reason"] = "Replacement failed independent checks. Stop and investigate."
                return result
        else:
            candidate = original
            result["after"] = before
    except Exception as exc:
        # A check that crashes supplies no evidence. Do not expose provider error text.
        result["reason"] = f"{stage} failed ({type(exc).__name__}). No answer released."
        return result

    del result["reason"]
    result.update(status="corrected" if findings else "kept",
                  verified=True, answer=deepcopy(candidate))
    return result


def review(request):
    """Review a supplied draft through the same gate as a live model response."""
    if type(request) is not dict or set(request) != {"task", "proposal"}:
        return blocked("Provide exactly task and proposal.")
    return solve(request["task"], lambda _: request["proposal"])
