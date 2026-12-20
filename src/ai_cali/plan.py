"""Check a small plan by counterexample search. Repair via a separate bitmask solver."""
from itertools import combinations

CHECK = "Check capacity, dependencies and ties. Search for a better feasible subset."
INVESTIGATE = "Rebuild the optimum from scratch using cost, benefit and prerequisite masks."


def validate(t):
    if set(t) != {"kind", "jobs", "capacity"} or type(t["capacity"]) is not int or t["capacity"] < 0:
        raise ValueError("Expected jobs and a nonnegative integer capacity only.")
    if type(t["jobs"]) is not list or len(t["jobs"]) > 16:
        raise ValueError("Exact search requires a list of at most 16 jobs.")
    ids = set()
    for j in t["jobs"]:
        if type(j) is not dict or set(j) != {"id", "cost", "benefit", "requires"}:
            raise ValueError("Each job needs exactly id, cost, benefit and requires.")
        if type(j["id"]) is not str or not j["id"].strip() or j["id"] in ids:
            raise ValueError("Use nonempty, unique string IDs.")
        ids.add(j["id"])
        if type(j["cost"]) is not int or j["cost"] < 1 or type(j["benefit"]) is not int:
            raise ValueError("Cost must be a positive integer and benefit an integer.")
        if type(j["requires"]) is not list or any(type(x) is not str for x in j["requires"]):
            raise ValueError("Use a list of prerequisite IDs.")
    if any(set(j["requires"]) - ids for j in t["jobs"]):
        raise ValueError("A prerequisite is undefined.")


def inspect(t, draft):
    jobs = {j["id"]: j for j in t["jobs"]}
    if (type(draft) is not list or any(type(x) is not str for x in draft)
            or len(set(draft)) != len(draft) or set(draft) - jobs.keys()):
        return ["Selection is missing or contains invalid, duplicate or unknown IDs."], {}
    chosen = set(draft)
    cost = sum(jobs[i]["cost"] for i in chosen)
    benefit = sum(jobs[i]["benefit"] for i in chosen)
    facts = {"cost": cost, "benefit": benefit}
    findings = []
    if cost > t["capacity"]:
        findings.append(f"Cost {cost} exceeds capacity {t['capacity']}.")
    if any(set(jobs[i]["requires"]) - chosen for i in chosen):
        findings.append("A selected job lacks a prerequisite.")
    if draft != sorted(chosen):
        findings.append("Selected IDs are out of canonical order.")
    if findings:
        return findings, facts

    # A feasible draft can still be inferior. Stop at the first witness.
    checked = 0
    for size in range(len(jobs) + 1):
        for ids in combinations(sorted(jobs), size):
            checked += 1
            other_cost = sum(jobs[i]["cost"] for i in ids)
            if other_cost > t["capacity"] or any(set(jobs[i]["requires"]).difference(ids) for i in ids):
                continue
            other_value = sum(jobs[i]["benefit"] for i in ids)
            if (-other_value, other_cost, ids) < (-benefit, cost, tuple(draft)):
                facts.update(counterexample=list(ids), counterexample_benefit=other_value)
                return ["Found a better feasible plan by benefit, cost or ID order."], facts
    facts["subsets_checked"] = checked
    return [], facts


def reconstruct(t):
    jobs = sorted(t["jobs"], key=lambda j: j["id"])
    bits = {job["id"]: 1 << i for i, job in enumerate(jobs)}
    needs = [sum(bits[x] for x in set(job["requires"])) for job in jobs]
    totals = [(0, 0, 0)]
    best_value, best_cost, best = 0, 0, []
    for mask in range(1, 1 << len(jobs)):
        bit = mask & -mask
        i = bit.bit_length() - 1
        cost, value, required = totals[mask ^ bit]
        cost += jobs[i]["cost"]
        value += jobs[i]["benefit"]
        required |= needs[i]
        totals.append((cost, value, required))
        if cost > t["capacity"] or required & ~mask or value < best_value:
            continue
        ids = [name for name, flag in bits.items() if mask & flag]
        if (value > best_value or cost < best_cost or
                (cost == best_cost and ids < best)):
            best_value, best_cost, best = value, cost, ids
    return best
