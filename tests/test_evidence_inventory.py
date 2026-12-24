import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from evidence_inventory import ROOT, INVENTORY, verified_paths
import test_live


class EvidenceInventoryTests(unittest.TestCase):
    def test_complete_inventory(self):
        self.assertEqual(len(verified_paths('acr01')), 8)
        self.assertEqual(len(verified_paths('acr01r')), 1)

    def test_original_four_record_false_pass_is_rejected(self):
        paths = [ROOT / 'docs' / 'acr01' / name for name in
                 ('handoff.json', 'monitor.json', 'paired.json', 'plan.json')]
        with patch.object(Path, 'glob', return_value=paths):
            with self.assertRaisesRegex(AssertionError, 'inventory mismatch'):
                test_live.LiveTests('test_recorded_desktop_evidence_replays').test_recorded_desktop_evidence_replays()

    def test_each_missing_record_and_unexpected_record(self):
        for group, expected in INVENTORY.items():
            paths = verified_paths(group)
            for omitted in paths:
                with self.subTest(group=group, omitted=omitted.name):
                    with patch.object(Path, 'glob', return_value=[p for p in paths if p != omitted]):
                        with self.assertRaisesRegex(AssertionError, 'inventory mismatch'):
                            verified_paths(group)
            for extra in (paths[0], paths[0].with_name('unexpected.json')):
                with patch.object(Path, 'glob', return_value=paths + [extra]):
                    with self.assertRaisesRegex(AssertionError, 'inventory mismatch'):
                        verified_paths(group)

    def test_modified_or_substituted_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'docs' / 'acr01', root / 'docs' / 'acr01')
            paths = verified_paths('acr01', root)
            for path in paths:
                original = path.read_bytes()
                path.write_bytes(original + b' ')
                with self.assertRaisesRegex(AssertionError, 'digest mismatch'):
                    verified_paths('acr01', root)
                path.write_bytes(original)
            paths[0].write_bytes(paths[1].read_bytes())
            with self.assertRaisesRegex(AssertionError, 'digest mismatch'):
                verified_paths('acr01', root)
