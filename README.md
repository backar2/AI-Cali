# AI Cali

AI Cali checks model answers for paired outcomes, constrained planning and
exact citation location. It keeps correct drafts, investigates discrepancies
from the original task and releases only verified answers.

The provider-independent [text adapter](docs/REGULATION.md#live-text-models)
can send verified findings back for one revision. The host connects the model.
In [ACR.01](docs/acr01/README.md), seven OpenCode Desktop tasks produced five
unchanged answers, one abstention and one incorrect citation. The free quota
blocked the Desktop revision. A separate Codex handoff using that recorded
draft corrected line 1,237 to 1,138. These cases do not establish general ability.

[ACR.01-R](docs/acr01r/README.md) completed an operator-assisted correction
in one fresh OpenCode Desktop session. LFM3-1.7B (free) initially reported
the quote absent. After AI Cali supplied a verified location, the same
session returned line 1,138 and the final check passed.

Python 3.11, standard library only.

Run an example: `python -B tools/cali.py examples/paired.json`

Run offline regression and integration checks in PowerShell

```powershell
$env:PYTHONPATH = "src"
python -B -m unittest discover -s tests -v
```

See [regulation guide](docs/REGULATION.md). Historical research infrastructure
and examination archives are not included in this initial public snapshot.
The framework is not a sandbox and assumes trusted callbacks and task inputs.

MIT license.

