"""Check paired transitions by conservation. Rebuild independently from the cells."""
CHECK = "Check changes in total successes, discordant counts and value balance."
INVESTIGATE = "Rebuild avoided and introduced failures directly from paired outcomes."
FIELDS = {"both_success", "old_only_success", "new_only_success", "neither_success",
          "saving_per_avoided", "loss_per_introduced", "total_cost"}


def validate(t):
    if set(t) != FIELDS | {"kind"}:
        raise ValueError("Missing or unsupported paired-outcome fields.")
    if any(type(t[k]) is not int or t[k] < 0 for k in FIELDS):
        raise ValueError("Use nonnegative integer counts and costs in a common unit.")
    if not any(t[k] for k in FIELDS if k.endswith("_success")):
        raise ValueError("No paired observations.")


def inspect(t, draft):
    old = t["both_success"] + t["old_only_success"]
    new = t["both_success"] + t["new_only_success"]
    delta = new - old
    changed = old + new - 2 * t["both_success"]
    facts = {"success_change": delta, "changed_cases": changed}
    if (type(draft) is not dict or set(draft) != {"avoided", "introduced", "net"}
            or any(type(x) is not int for x in draft.values())):
        return ["Incomplete or invalid counts and net value."], facts
    a, b = draft["avoided"], draft["introduced"]
    facts.update(reported_change=a-b, net=draft["net"])
    findings = []
    if min(a, b) < 0 or a+b != changed:
        findings.append("Failure transitions do not account for the changed cases.")
    if a-b != delta:
        findings.append(f"Claimed improvement {a-b} conflicts with the success change {delta}.")
    # Derive the introduced count from authoritative conservation totals, not the draft.
    saving = t["saving_per_avoided"]
    expected_introduced = (changed - delta) // 2
    implied = saving * delta + (saving - t["loss_per_introduced"]) * expected_introduced - t["total_cost"]
    if draft["net"] != implied:
        findings.append("Reported net conflicts with the success and cost balance.")
    return findings, facts


def reconstruct(t):
    # Old failure → new success, and old success → new failure.
    avoided = t["new_only_success"]
    introduced = t["old_only_success"]
    net = avoided * t["saving_per_avoided"] - introduced * t["loss_per_introduced"]
    return {"avoided": avoided, "introduced": introduced, "net": net - t["total_cost"]}
