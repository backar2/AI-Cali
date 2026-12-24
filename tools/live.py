"""Relay one task to a text model via line-oriented standard streams."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_cali import blocked
from ai_cali.live import cooperate
from ai_cali.strict_json import decode


def exchange(prompt):
    print(prompt, file=sys.stderr, flush=True)
    line = sys.stdin.buffer.readline()
    if not line:
        raise EOFError
    return line.decode("utf-8").rstrip("\r\n")


def main():
    if len(sys.argv) != 3:
        result = blocked("Usage: tools/live.py task.json MODEL (or - for a task line on stdin)")
    else:
        try:
            path, model = sys.argv[1:]
            data = sys.stdin.buffer.readline() if path == "-" else Path(path).read_bytes()
            result = cooperate(decode(data), model, exchange)
        except (ValueError, OSError, RecursionError):
            result = blocked("Unreadable or malformed task.")
    try:
        output = json.dumps(result, indent=2, allow_nan=False)
    except (ValueError, TypeError, OverflowError, RecursionError):
        # Never release a partial or verified record that cannot be serialized.
        result = blocked("Result serialization failed. No answer released.")
        output = json.dumps(result, indent=2, allow_nan=False)
    print(output)
    return 0 if result["verified"] else 2


if __name__ == "__main__":
    sys.exit(main())
