"""Read one JSON draft from a file or stdin. Print the verified result or block."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_cali import blocked, review


def unique_object(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON fields.")
    return result


def finite_only(_):
    raise ValueError("Non-finite JSON value.")


def parse_number(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Out-of-range number.")
    return number


def main():
    if len(sys.argv) != 2:
        result = blocked("Usage: tools/cali.py request.json (or - for stdin)")
    else:
        try:
            path = sys.argv[1]
            data = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
            request = json.loads(data, object_pairs_hook=unique_object, parse_constant=finite_only,
                                 parse_float=parse_number)
            result = review(request)
        except (ValueError, OSError, RecursionError):
            result = blocked("Input unreadable or malformed. Check the file, duplicate fields and numbers.")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["verified"] else 2


if __name__ == "__main__":
    sys.exit(main())
