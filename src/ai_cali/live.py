"""Bounded text-model cooperation. The host owns transport and model identity."""
from copy import deepcopy
import json
from time import perf_counter, process_time

from . import blocked, solve
from .strict_json import decode


INSTRUCTIONS = {
    "paired": "Compare new to old on the same cases. Return an object with integer fields "
              "avoided (failures avoided), introduced (failures introduced), and net "
              "(total savings minus losses minus the one total cost).",
    "plan": "Select jobs within capacity including all prerequisites. Maximize total benefit, "
            "then minimize cost, then choose the lexicographically smallest sorted ID list. "
            "Empty selection is allowed. Return only the sorted JSON array of selected IDs.",
    "citation": "Locate the exact whole line including spaces in the supplied texts. "
                "Return an object with source (label) and line (one-based integer). "
                "Return null if absent.",
}


def cooperate(task, model, generate):
    """generate(prompt) returns the complete JSON response text for one turn."""
    if type(model) is not str or not model.strip():
        return blocked("Supply a model identifier.")
    started, cpu = perf_counter(), process_time()
    mission = deepcopy(task)
    turns = []

    def ask(inputs, feedback=None):
        prompt = ("Solve using only the supplied data. No tools or files. Reply with one line "
                  "of JSON, no markdown or explanation. " + INSTRUCTIONS[inputs["kind"]]
                  + " Task: " + json.dumps(inputs, allow_nan=False))
        if feedback is not None:
            prompt += " Reconsider your answer using this checked analysis: " + json.dumps(feedback)
        turn = {"prompt": prompt}
        turns.append(turn)
        start = perf_counter()
        try:
            raw = generate(prompt)
        finally:
            turn["elapsed_s"] = perf_counter() - start
        if type(raw) is not str:
            raise TypeError("Expected text.")
        turn["response"] = raw
        return decode(raw)

    record = solve(mission, ask, revise=ask)
    record.update(task=mission, model=model, turns=turns, elapsed_s=perf_counter() - started,
                  cpu_s=process_time() - cpu)
    return record
