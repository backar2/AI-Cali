# ACR.01-R · Same-session Desktop correction

**Passed with an operator-assisted relay on 2026-12-21 UTC.** OpenCode Desktop
in the AI-Cali-public workspace displayed LFM3-1.7B (free) throughout both
turns. The picker identified provider `openrouter` and model
`liquid/lfm-3-1.7b:free`. This is the visible selection. The underlying
serving instance cannot be authenticated from the UI.

[Complete adapter record and Desktop observations](monitor.json) ·
[Original task and prior blocked run](../acr01/monitor.json) ·
[Offline replay test](../../tests/test_acr01r.py)

## What changed

1. The unchanged adapter from `7ea675a` received only the original monitor
   task. The first prompt asked for an exact location or `null` if absent.
   The final response was literally `null`. That was a false absence claim,
   not a missing reply or JSON parsing failure.
2. AI Cali automatically rejected the missing location. Its initial
   “No unique matching line” message is generic for a null draft. Only the
   subsequent task-only search established uniqueness. It found `timeout`
   on line 1,138 and checked that location against the supplied source.
3. The same running adapter generated the follow-up with the original task,
   discrepancy and verified reconstruction. The same Desktop session returned
   `{"source":"monitor","line":1138}`. The checker read the line again,
   returned `corrected` with `verified=true` and exited 0.
4. A separate count of the 1,180 lines located both the first and last
   occurrence at 1,138. The replay test also enumerates every matching line.
   The regulator supplied the answer and the model adopted it. One observed
   correction cannot establish an improvement rate or lasting learning.

## Relay and reliability

The operator used Windows accessibility controls and a persistent Python
process running `tools/live.py - openrouter/liquid/lfm-3-1.7b:free`. Each
stderr prompt went to the composer. Only the final displayed answer went
back to stdin, unchanged. No model API, OpenCode CLI, local model or
substitute response was used. The operator handled UI focus, submission,
observation and transfer. Analysis, feedback construction and release were
automatic. This repository does not include an unattended Desktop driver.

Before sending, compare the **entire** focused composer value with the
pending prompt, excluding only the UI field label and the protocol newline.
Check the model, workspace and enabled Send control. On mismatch, refocus,
re-enter and recheck. Confirm the posted text and session identifier before
accepting the final reply. Both posts matched, at 7,427 and 7,681 characters.
The session identifier was compared locally and omitted from publication.

- **Transport.** The earlier single-letter submission was outside this run.
  An empty composer was caught before sending. A click left the full draft
  unsent, so the operator checked that no message posted, verified the draft
  again and used Enter. A temporary accessibility read failure during the
  revision cleared without a resend or session change.
- **Separate stopped attempt.** Free Models Router received the complete
  monitor prompt in another fresh session. Desktop stalled at “Waiting for
  shell” despite the no-tools instruction. The operator stopped that attempt
  and closed adapter input after 576.28 seconds. No final proposal was
  captured. It contributes no model accuracy result.
- **Provider availability.** The earlier ACR.01 quota failure remains
  documented separately. No quota error was observed in the successful
  two-turn exchange. Both replies arrived in one session without a handoff.

## Measurements and verification

The successful run took 184.95 seconds including relay delays (79.31 and
105.64 seconds per exchange). Python process CPU registered 0 seconds at
timer resolution. Desktop showed 12k / 262k context and 2.11% cache hit.
The model was labelled free. No billed amount, per-turn charge, remote CPU
time or energy measurement was available.

With Python 3.11 and `src` on PYTHONPATH, run
`python -B -m unittest discover -s tests -v`. All 32 baseline tests and
the new replay test passed. Replay checks the prompts, responses, decisions
and recorded continuity flags offline. It cannot independently attest to
Desktop activity or guarantee another live run will behave identically.
