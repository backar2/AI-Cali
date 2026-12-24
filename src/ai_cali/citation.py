"""Validate exact one-line references against supplied, trusted text only."""
CHECK = "Read the proposed source and line. Compare with the required text exactly."
INVESTIGATE = "Search all supplied sources without using the proposed location."


def physical_lines(text):
    """Use physical source lines, not Unicode paragraph or page separators."""
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def validate(t):
    if set(t) != {"kind", "quote", "sources"}:
        raise ValueError("Provide only kind, quote and sources.")
    q = t["quote"]
    if type(q) is not str or not q.strip() or "\n" in q or "\r" in q:
        raise ValueError("Specify a single nonempty line, without the line ending.")
    if type(t["sources"]) is not dict or not t["sources"]:
        raise ValueError("No reference sources.")
    for name, text in t["sources"].items():
        if type(name) is not str or not name.strip() or type(text) is not str:
            raise ValueError("Each source must have a name and a text value.")


def inspect(t, draft):
    if draft is None:
        return ["No citation location supplied; existence and uniqueness are not established by this answer."], {}
    if (type(draft) is not dict or set(draft) != {"source", "line"}
            or type(draft["source"]) is not str or type(draft["line"]) is not int):
        return ["A citation requires a source name and integer line."], {}
    if draft["source"] not in t["sources"]:
        return ["Unknown source."], {}
    lines = physical_lines(t["sources"][draft["source"]])
    pos = draft["line"]
    if not 1 <= pos <= len(lines) or lines[pos-1] != t["quote"]:
        return ["The cited line does not match the required text."], {"exact_match": False}
    return [], {"exact_match": True}


def inspect_repair(t, draft):
    """Check the location and independently count exact whole-line matches."""
    issues, facts = inspect(t, draft)
    if issues:
        return issues, facts
    # Unlike reconstruction, count every match without choosing a location.
    matches = sum(physical_lines(text).count(t["quote"]) for text in t["sources"].values())
    if matches != 1:
        return ["Citation repair requires a unique exact matching line."], dict(facts, matching_lines=matches)
    return issues, facts


def reconstruct(t):
    found = None
    for name, text in t["sources"].items():
        for number, line in enumerate(physical_lines(text), start=1):
            if line == t["quote"]:
                if found is not None:
                    return None
                found = {"source": name, "line": number}
    return found
