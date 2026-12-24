"""Frozen public evidence inventory; hashes normalize physical file newlines."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = {
    'acr01': {
        'absent.json': 'af4185ae8c6e7159255f3ecb8a4411594937758e81fdf24e775b998fdb779599',
        'citation.json': '1b1e8da2848e2b591d2048b01096b00666d422cbe6cb6409fb263bbec5f0bf71',
        'handoff.json': 'a9f981af94de8a0a49a99193d6b6e97719da577bb1a557638a7a98cad4f099f7',
        'log.json': 'a82fdc6ce2eb980a88d3a6616cfc1c2ac6a04baba4d9131388b5a712e98e642c',
        'monitor.json': 'ac946d5c0c7da5f801a23f60bbe035e596dcd7a6c0ffa4d867d87dc9d7b7e87b',
        'paired.json': '801a3fa0375a6dac85e1e54228dfc2973519eae06ce5c822744dc559403013ae',
        'plan.json': 'e6a1d88f304b8c326089a4fd97b627bb7b5dd371b0e35a058e6a6e17563ce2c4',
        'volume.json': 'ed6614b9b643c02e1be6fd333ab005980dabfe20c259cbb6327847c2e74962c2',
    },
    'acr01r': {
        'monitor.json': '4062f3d6b1b77b2b0dc9f6a866a9add66f359c685eaf22ca7bea08e17ffd6f2f',
    },
}


def verified_paths(group, root=ROOT):
    expected = INVENTORY[group]
    directory = root / 'docs' / group
    paths = sorted(directory.glob('*.json'))
    actual = Counter(p.name for p in paths)
    if actual != Counter(expected.keys()):
        raise AssertionError(f'{group}: evidence inventory mismatch: {actual}')
    for path in paths:
        if path.parent != directory or path.is_symlink() or not path.is_file():
            raise AssertionError(f'{group}: invalid evidence path: {path.name}')
        digest = sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
        if digest != expected[path.name]:
            raise AssertionError(f'{group}: evidence digest mismatch: {path.name}')
    return paths
