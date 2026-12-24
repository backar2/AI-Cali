# ACR.01 verification

Seven synthetic tasks ran in fresh OpenCode Desktop sessions on December
20–21, 2026. A local operator relayed the standard-stream adapter prompts
through the UI and returned the displayed JSON using accessibility controls.
The regulator selected the checks, investigated failed drafts and generated
feedback automatically. The relay checked the composer text before sending.
No historical examination was rerun.

The first six tasks used `opencode/subq-savant-1.4-free`. The available
OpenCode Free selection changed before the monitor task, which used
`opencode/muse-ember-1.1-free` at Medium. The links contain the original tasks,
prompts, responses, decisions and measurements.

| Task | Initial result | Release | Seconds |
|---|---|---|---:|
| [Paired](paired.json) | 47 avoided, 28 introduced, net 46 | Kept | 21.83 |
| [Planning](plan.json) | C, H, I, J, K, L, O at cost 34 and benefit 96 | Kept after 65,536 subsets | 228.56 |
| [Indented line](citation.json) | log, line 3 | Kept | 9.50 |
| [Absent quote](absent.json) | Correct abstention | No citation released | 13.29 |
| [Larger paired sample](volume.json) | 517,483 avoided, 284,367 introduced, net 1,668,819 | Kept | 51.90 |
| [Event log](log.json) | events, line 183 | Kept | 51.75 |
| [Monitor log](monitor.json) | monitor, line 1,237 | Blocked at revision | 61.74 |

## Where regulation changed the answer

The monitor log contains 1,180 lines. The initial citation was out of range.
A search from the original text found the only exact match at line 1,138.
The checker read that line directly before offering the correction. Desktop
restored the prompt after submission. Both submissions of the same feedback
hit the daily free-message limit. The relay closed input and the adapter
withheld the answer. There was no successful Desktop revision.

In a [separate handoff](handoff.json), the adapter replayed that recorded
draft, regenerated the identical feedback and received a revision from the
Codex GPT-6 host session. The returned line 1,138 passed direct verification.
This took 7.51 seconds excluding the original run. The analytical search
supplied the correction. The host accepted it. This is one assisted correction
on the same task, with no evidence of an independent model discovery or a
repeatable improvement rate. The failed run stays blocked. The adapter never
switches models automatically.

## Evidence limits

- Tasks were added as the investigation proceeded. This is a demonstration
  with no randomized comparison or estimate of improvement over an unaided retry.
  Only citation required correction. Planning and paired corrections were
  exercised separately with scripted test responses.
- Wall times include operator and UI delays. Python CPU excludes the desktop
  and remote model and may round to zero. Desktop context and cache figures
  are session-level display readings. They do not measure per-turn cost,
  inference time, memory or energy.
- Model labels and transcripts are operator observations. Offline tests replay
  the decision path and check the link between the two monitor records.
  They cannot authenticate the service or reproduce a fresh generation.
- Investigation is independent of the draft. The same rules check both
  answers and may share specification errors. The evidence supports only
  the three documented contracts.

## Replay inventory

The replay tests require all eight ACR.01 JSON records and the separate ACR.01R monitor record. The frozen filename and SHA-256 inventory is in tests/evidence_inventory.py. Hashes normalize physical file newlines for cross-platform checkouts. Missing, extra, repeated or changed records fail before replay. These hashes detect changes against the committed baseline, not authenticity of the original model service. Historical transcripts are unchanged.
