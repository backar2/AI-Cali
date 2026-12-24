# Active cognitive regulation

The unit of work is an AI draft and an independently supplied task. The draft does not identify its own error. The caller specifies the kind of work and the trusted inputs. Keep the two separate.

## Use it

From the repository root, run any of the examples below. Replace the file with a request following the same structure. Python 3.11 needs no additional packages.

```powershell
.\cali.ps1 examples\paired.json
.\cali.ps1 examples\plan.json
.\cali.ps1 examples\citation.json
```

For a pipeline, send one UTF-8 JSON object to `py -3.11 -I -B tools/cali.py -`. It also accepts a file path. Results go to standard output. Duplicate fields and non-finite numbers are rejected. Only consume `answer` when the process exits 0 and `verified` is true. Discard output on a process error. Exit 2 means the answer was withheld. If the result cannot be serialized as strict JSON, the CLI emits a minimal blocked record instead; integer conversion limits remain enabled. The trace may contain the original draft and IDs. Keep it private.

## Live text models

Use the inner task object without a proposal. With `src` on the Python import
path, pass a trusted function that sends a prompt to your model and returns
the entire response as a string.

```python
from ai_cali.live import cooperate

def checked_text(task, model_id, generate):
    record = cooperate(task, model_id, generate)
    if not record["verified"]:
        raise ValueError(record["reason"])
    return record["answer"]
```

For a desktop or subprocess relay, run `python -I -B tools/live.py - MODEL_ID`.
Replace `MODEL_ID` with the selected model. Supply one UTF-8 task line on stdin,
or replace `-` with a task file. For example, start with this task line.

```json
{"kind":"citation","quote":"ready","sources":{"note":"draft\nready"}}
```

Forward each stderr prompt unchanged to the model. Return its single line of
JSON on stdin without editing it. Start in a fresh session and keep any follow-up
in that session. Close input on transport failure. Read stdout for the final
record and apply the same exit and verification rules as for draft review.
The host handles UI or network access, model selection, deadlines and quota.
There is no bundled desktop driver. Only send authorized task data.

The first prompt contains the task and output instructions. On a discrepancy,
the existing investigator and checker must produce a verified reconstruction
before the adapter sends the draft, findings, measurements and reconstruction
back to the model. The same checker reviews the returned revision against the
unchanged task. A failed revision blocks release even when the analytical
answer was correct. Invalid JSON, duplicate keys, non-finite numbers and
transport failures block the exchange. Valid JSON with an invalid answer shape
goes through the domain checker.

The record includes prompts, raw replies, wall time and process CPU time.
Model identity comes from the host. A missing reply leaves the turn without
a response field. Treat all traces as sensitive and untrusted. Only the
verified `answer` is eligible for use. See [the live evidence](acr01/README.md).

## How draft review intervenes

1. Validate the task. Block unknown constraints or unsupported inputs.
2. Keep the initial answer and check it against the original task. A correct answer returns `kept`. No repair is attempted.
3. On a concrete discrepancy, investigate once from a fresh copy of the task. The investigator receives no draft, proposed diagnosis or preferred conclusion.
4. Check the replacement against the unchanged inputs. A verified replacement returns `corrected`. Otherwise return `blocked` and a null answer. There is no retry loop, automatic learning or external action.

The incident record includes `steps`, `findings`, `before` and `after` when available. A failure result also gives a reason. The same checker reviews both answers. The reconstruction uses a different calculation or search. These paths can still share a mistaken specification.

Citation line numbers count physical LF, CRLF and CR line endings only. Other Unicode separators remain literal text, including form feeds in Python source.

A null citation draft supplies no location; it does not establish absence or ambiguity. A proposed repair must pass a separate verification count of exact whole-line matches across all supplied sources, including before feedback and after a live revision where supported. The verifier does not trust the investigator to enforce uniqueness. An unresolved repair remains blocked.

## Supported tasks

| Example | Input and output contract | Independent method and limits |
|---|---|---|
| [Paired outcomes](../examples/paired.json) | Four counts partition old and new **successes**. All amounts use a common integer unit. The cost is for the entire sample. Draft fields are avoided and introduced failure counts and net value. | Compare changes in total successes, changed cases and total value. Derive expected net exclusively from task totals, independently of draft counts. Reconstruct from the two discordant cells. The historical F21 example uses 400 cases and total cost 80. The initial −470 becomes −170. Neither number establishes a causal effect or permits rollout. |
| [Dependency plan](../examples/plan.json) | At most 16 jobs. Each has a unique ID, positive integer cost, integer benefit and prerequisite IDs. Capacity is a nonnegative integer. The answer lists selected IDs in sorted order. | Search for feasible counterexamples, then solve independently with bitmasks if needed. Maximize benefit, minimize cost, then prefer the lexicographically smallest sorted list. Empty selection is allowed. Cycles require all members together. In the example the cost stays at six while benefit rises from nine to thirteen. The list expresses membership, not execution order. |
| [Exact citation](../examples/citation.json) | Provide the exact single line including indentation, trusted document text keyed by label, and a proposed label and one-based line number. No paths or links are opened from the payload. | Verify the proposed line directly. If wrong, search all supplied texts. Correct only a unique match. A valid location remains acceptable if the quote also occurs elsewhere. This confirms text location only. It cannot validate the source or infer support for a broader claim. |

## Connect an AI host

With `src` on the Python import path, use the following inside the host before exposing a decision.

```python
from ai_cali import solve

def checked_response(task, model):
    record = solve(task, model.propose)
    if not record["verified"]:
        raise ValueError(record["reason"])
    return record["answer"]
```

The host supplies `model.propose(task_copy)` and returns a structured Python value. The task is the inner `task` object from the examples. The package does not choose a provider or call a network service. Use `review(request)` for an existing draft.

For a new domain use `regulate(task, propose, inspect=check, investigate=rebuild)`. The trusted host validates the task first. Callbacks work on copies and must return plain data. The checker receives the task and candidate and returns a list of violations and a dictionary of measured evidence. Approval requires an empty list and nonempty evidence. On failure, the investigator receives only the task and returns a replacement for the same checker. Define meaningful evidence and measure success outside the proposer. An empty or malformed approval, callback exception or failed repair blocks release. This interface cannot establish that a host-supplied check is sound or that callbacks are independent.

Keep checks and reconstruction side-effect free. The local process does not sandbox Python, undo actions, inspect hidden model reasoning, or intercept other applications. Enforcement applies only to calls through these entry points.
