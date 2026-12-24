"""Read one JSON draft from a file or stdin. Print the verified result or block."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_cali import blocked, review
from ai_cali.strict_json import decode


def main():
    if len(sys.argv) != 2:
        result = blocked("Usage: tools/cali.py request.json (or - for stdin)")
    else:
        try:
            path = sys.argv[1]
            data = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
            request = decode(data)
            result = review(request)
        except (ValueError, OSError, RecursionError):
            result = blocked("Input unreadable or malformed. Check the file, duplicate fields and numbers.")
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
