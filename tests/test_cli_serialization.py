import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CliSerializationTests(unittest.TestCase):
    def run_case(self, script, digits):
        n = 10 ** digits
        task = dict(kind='paired', both_success=1, old_only_success=0,
                    new_only_success=n, neither_success=0,
                    saving_per_avoided=n, loss_per_introduced=0, total_cost=0)
        proposal = dict(avoided=0, introduced=0, net=0)
        args = [sys.executable, '-I', '-B', '-X', 'int_max_str_digits=4300', str(ROOT / 'tools' / script), '-']
        if script == 'live.py':
            args.append('test-model')
            payload = json.dumps(task) + '\n' + json.dumps(proposal) + '\n'
        else:
            payload = json.dumps(dict(task=task, proposal=proposal))
        return subprocess.run(args, input=payload, text=True, capture_output=True, timeout=15)

    def test_large_valid_calculation_blocks_serialization(self):
        p = self.run_case('cali.py', 3000)
        self.assertEqual(p.returncode, 2, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['verified'])
        self.assertIsNone(result['answer'])
        self.assertIn('serializ', result['reason'].lower())
        self.assertNotIn('Traceback', p.stderr)

    def test_serializable_large_result_is_preserved(self):
        p = self.run_case('cali.py', 2100)
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.assertTrue(result['verified'])
        self.assertEqual(result['answer']['net'], 10 ** 4200)

    def test_live_cli_blocks_unserializable_reconstruction(self):
        p = self.run_case('live.py', 3000)
        self.assertEqual(p.returncode, 2, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['verified'])
        self.assertIsNone(result['answer'])
        self.assertIn('serializ', result['reason'].lower())
        self.assertNotIn('Traceback', p.stderr)
